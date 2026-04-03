"""
RAG-сервис для подбора релевантных статей ТК РФ из CSV-датасета.

Формат ответа: до 3 статей, каждая содержит номер и текст.
Источник данных: KodeksMIN.csv.
"""

import csv
import json
import logging
import math
import re
import urllib.request
import urllib.error
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from django.conf import settings
from django.db import IntegrityError

from ..models import Answer, Question

logger = logging.getLogger(__name__)

DATASET_PATH = Path(
    r"C:\Users\sigma\pasha_bvi\KodeksMIN.csv"
)

MODEL_DIR = Path(
    r"C:\Users\sigma\pasha_bvi\Qwen3-4B-legal-assistant"
)

COL_PROBLEM = "Проблема пользователя"
COL_DESCRIPTION = "Подробное описание проблемы"
COL_ARTICLE_NUMBERS = "Номера статей"
COL_ARTICLE_TEXT = "Текст статей"

MAX_ARTICLES_IN_RESPONSE = 3

STOP_WORDS = {
    "и", "в", "во", "на", "по", "к", "ко", "о", "об", "от", "до", "за", "из", "у",
    "а", "но", "или", "ли", "же", "что", "как", "так", "это", "тот", "та", "те",
    "я", "мы", "вы", "он", "она", "они", "мой", "моя", "мое", "мои", "твой", "ваш",
    "есть", "был", "была", "были", "будет", "уже", "очень", "просто", "если", "когда",
    "мне", "меня", "мной", "мною", "с", "со", "для", "при", "без", "под", "над",
    "не", "ни", "да", "нет",
}


def _normalize_text(text: str) -> str:
    return " ".join((text or "").lower().split())


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[а-яёa-z0-9]+", _normalize_text(text))
    return [tok for tok in tokens if len(tok) > 2 and tok not in STOP_WORDS]


@dataclass
class ArticleRecord:
    problem: str
    description: str
    article_numbers: str
    article_text: str
    tokens: List[str]


class LLMService:
    _initialized = False
    _records: List[ArticleRecord] = []
    _idf: Dict[str, float] = {}
    _load_error: Optional[str] = None
    _model_initialized = False
    _model = None
    _tokenizer = None
    _device: str = "cpu"
    _model_load_error: Optional[str] = None

    def __init__(self) -> None:
        if not LLMService._initialized:
            self._initialize_dataset()
        if not LLMService._model_initialized:
            self._initialize_model()

    def _initialize_dataset(self) -> None:
        LLMService._records = []
        LLMService._idf = {}
        LLMService._load_error = None

        if not DATASET_PATH.exists():
            msg = f"CSV-датасет не найден: {DATASET_PATH}"
            logger.error(msg)
            LLMService._load_error = msg
            LLMService._initialized = True
            return

        try:
            with DATASET_PATH.open("r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file, delimiter=";", quotechar='"')
                for row in reader:
                    problem = (row.get(COL_PROBLEM) or "").strip()
                    description = (row.get(COL_DESCRIPTION) or "").strip()
                    numbers = (row.get(COL_ARTICLE_NUMBERS) or "").strip()
                    article_text = (row.get(COL_ARTICLE_TEXT) or "").strip()
                    if not numbers and not article_text:
                        continue
                    combined = " ".join([problem, description, numbers, article_text])
                    tokens = _tokenize(combined)
                    LLMService._records.append(ArticleRecord(problem, description, numbers, article_text, tokens))

            if not LLMService._records:
                msg = "CSV-датасет пустой или не содержит валидных строк"
                logger.error(msg)
                LLMService._load_error = msg
                LLMService._initialized = True
                return

            LLMService._idf = self._build_idf(LLMService._records)
            LLMService._initialized = True
            logger.info("RAG-датасет загружен: %s записей", len(LLMService._records))
        except Exception as exc:
            LLMService._load_error = str(exc)
            LLMService._initialized = True
            logger.exception("Ошибка загрузки CSV-датасета: %s", exc)

    def _initialize_model(self) -> None:
        """
        Загружает локальную LLM из папки Qwen3-4B-legal-assistant.
        Если не удалось (нет зависимостей/файлов) — сервис продолжит работать в режиме
        RAG-only (fallback без генерации).
        """
        LLMService._model = None
        LLMService._tokenizer = None
        LLMService._device = "cpu"
        LLMService._model_load_error = None

        try:
            import torch  # type: ignore
            from transformers import AutoTokenizer  # type: ignore
            from peft import AutoPeftModelForCausalLM  # type: ignore
        except Exception as exc:  # ImportError и прочее
            LLMService._model_load_error = f"Не удалось импортировать torch/transformers: {exc}"
            LLMService._model_initialized = True
            logger.warning("[LLMService] %s", LLMService._model_load_error)
            return

        if not MODEL_DIR.exists():
            LLMService._model_load_error = f"Папка модели не найдена: {MODEL_DIR}"
            LLMService._model_initialized = True
            logger.error("[LLMService] %s", LLMService._model_load_error)
            return

        try:
            # Важно: 4B модель может не помещаться в RAM/VRAM и падать на Windows.
            # Используем device_map/offload, чтобы снизить риск падения процесса.
            has_cuda = bool(torch.cuda.is_available())
            dtype = torch.float16 if has_cuda else torch.float32

            # Без GPU на Windows у 4B моделей часто нативные крэши (0xC0000005).
            # Чтобы не убивать Django-процесс, на CPU LLM не загружаем.
            if not has_cuda:
                LLMService._model_load_error = (
                    "CUDA не обнаружена. Qwen3-4B (base+LoRA) на CPU в этом окружении "
                    "часто падает нативным крэшем. Используем RAG-only режим."
                )
                LLMService._model_initialized = True
                logger.warning("[LLMService] %s", LLMService._model_load_error)
                return

            local_only = bool(getattr(settings, "LLM_LOCAL_FILES_ONLY", False))
            offload_dir = Path(getattr(settings, "BASE_DIR", Path.cwd())) / "llm_offload"
            offload_dir.mkdir(parents=True, exist_ok=True)

            # Папка содержит LoRA-адаптер, а токенизатор обычно у базовой модели.
            base_model = None
            adapter_cfg = MODEL_DIR / "adapter_config.json"
            if adapter_cfg.exists():
                try:
                    cfg = json.loads(adapter_cfg.read_text(encoding="utf-8"))
                    base_model = cfg.get("base_model_name_or_path")
                except Exception:
                    base_model = None

            tokenizer_source = base_model or str(MODEL_DIR)
            logger.info(
                "[LLMService] Загрузка tokenizer из %s (local_files_only=%s)",
                tokenizer_source,
                local_only,
            )
            tokenizer = AutoTokenizer.from_pretrained(
                tokenizer_source,
                local_files_only=local_only,
                trust_remote_code=True,
            )

            if tokenizer.pad_token_id is None and tokenizer.eos_token is not None:
                tokenizer.pad_token = tokenizer.eos_token

            logger.info(
                "[LLMService] Загрузка LoRA+base из %s (local_files_only=%s, cuda=%s) с device_map",
                MODEL_DIR,
                local_only,
                has_cuda,
            )
            model = AutoPeftModelForCausalLM.from_pretrained(
                MODEL_DIR,
                local_files_only=local_only,
                trust_remote_code=True,
                torch_dtype=dtype,
                low_cpu_mem_usage=True,
                device_map="auto",
                offload_folder=str(offload_dir),
            )
            model.eval()

            LLMService._tokenizer = tokenizer
            LLMService._model = model
            LLMService._device = "cuda" if has_cuda else "cpu"
            LLMService._model_initialized = True
            logger.info("[LLMService] LLM загружена успешно (%s)", LLMService._device)
        except Exception as exc:
            LLMService._model_load_error = str(exc)
            LLMService._model_initialized = True
            logger.exception("[LLMService] Ошибка загрузки LLM: %s", exc)

    def _build_idf(self, records: List[ArticleRecord]) -> Dict[str, float]:
        n_docs = len(records)
        df = Counter()
        for rec in records:
            for tok in set(rec.tokens):
                df[tok] += 1
        return {tok: math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0) for tok, freq in df.items()}

    def generate_answer(self, question: Question) -> Optional[Answer]:
        try:
            question = Question.objects.get(pk=question.pk)
            if hasattr(question, "answer"):
                if question.status != "answered":
                    question.status = "answered"
                    question.save(update_fields=["status"])
                return question.answer

            top_records = self._retrieve_top_records(question.text, MAX_ARTICLES_IN_RESPONSE)
            answer_text, rag_context = self._generate_with_rag(question.text, top_records)
            confidence = self._estimate_confidence(answer_text)

            try:
                answer = Answer.objects.create(
                    question=question,
                    text=answer_text,
                    verification_stage="stage1",
                    confidence_score=confidence,
                    rag_context=rag_context,
                )
                question.status = "answered"
                question.save(update_fields=["status"])
                return answer
            except IntegrityError:
                question.refresh_from_db()
                if hasattr(question, "answer"):
                    if question.status != "answered":
                        question.status = "answered"
                        question.save(update_fields=["status"])
                    return question.answer
                question.status = "failed"
                question.save(update_fields=["status"])
                return None
        except Exception as exc:
            logger.exception("Ошибка генерации RAG-ответа: %s", exc)
            try:
                question = Question.objects.get(pk=question.pk)
                if question.status == "processing":
                    question.status = "failed"
                    question.save(update_fields=["status"])
            except Exception:
                logger.exception("Не удалось обновить статус вопроса в failed")
            return None

    def _build_rag_response(self, query: str) -> Tuple[str, str]:
        if LLMService._load_error:
            return (
                "Не удалось загрузить датасет для поиска статей. Проверьте путь к CSV и кодировку файла.",
                f"Ошибка загрузки датасета: {LLMService._load_error}",
            )
        if not LLMService._records:
            return "Датасет статей пуст.", "records=0"

        top_records = self._retrieve_top_records(query, MAX_ARTICLES_IN_RESPONSE)
        if not top_records:
            return "Не удалось подобрать релевантные статьи по вашему запросу.", "no_matches"

        lines: List[str] = []
        context_parts: List[str] = []
        for idx, (rec, score) in enumerate(top_records, start=1):
            num = rec.article_numbers.strip() or "(номер не указан)"
            txt = rec.article_text.strip() or "(текст статьи отсутствует)"
            lines.append(f"{idx}. Статья {num}")
            lines.append(f"Текст: {txt}")
            lines.append("")
            context_parts.append("\n".join([
                f"rank={idx}",
                f"score={score:.4f}",
                f"article_numbers={num}",
                f"problem={rec.problem[:300]}",
                f"description={rec.description[:300]}",
            ]))
        return "\n".join(lines).strip(), "\n\n---\n\n".join(context_parts)

    def _generate_with_rag(
        self,
        question_text: str,
        top_records: List[Tuple[ArticleRecord, float]],
    ) -> Tuple[str, str]:
        """
        RAG -> LLM: формируем контекст из 1-3 статей и просим LLM дать ответ.
        Если LLM недоступна — возвращаем статьи напрямую (fallback).
        """
        if not top_records:
            return "Не удалось подобрать релевантные статьи по вашему запросу.", "no_matches"

        # Контекст для модели (только статьи, без внутреннего логирования)
        articles_block_lines: List[str] = []
        rag_context_parts: List[str] = []
        for idx, (rec, score) in enumerate(top_records, start=1):
            num = rec.article_numbers.strip() or "(номер не указан)"
            txt = rec.article_text.strip() or "(текст статьи отсутствует)"
            articles_block_lines.append(f"Статья {num}\n{txt}")
            rag_context_parts.append(
                "\n".join(
                    [
                        f"rank={idx}",
                        f"score={score:.4f}",
                        f"article_numbers={num}",
                        f"problem={rec.problem[:300]}",
                        f"description={rec.description[:300]}",
                    ]
                )
            )
        articles_block = "\n\n---\n\n".join(articles_block_lines)
        rag_context = "\n\n---\n\n".join(rag_context_parts)

        # Промпт для LLM (единый для всех бэкендов)
        system_prompt = (
            "Ты — юридический консультант по трудовому праву РФ. "
            "Отвечай ТОЛЬКО на русском языке. "
            "Используй ТОЛЬКО статьи, приведённые ниже — не придумывай других статей. "
            "Давай конкретный, практичный ответ. Не генерируй шаблоны и примеры форматирования."
        )
        user_prompt = (
            f"Вопрос: {question_text}\n\n"
            f"Релевантные статьи Трудового кодекса РФ:\n{articles_block}\n\n"
            "На основании ТОЛЬКО этих статей дай краткий ответ:\n"
            "1. Какие права есть у работника в этой ситуации (со ссылкой на номер статьи)\n"
            "2. Что конкретно делать (пошаговые действия)\n"
            "3. Куда обращаться за защитой прав\n"
            "Отвечай по существу, без вступлений и без примеров форматирования."
        )

        # --- Попытка 1: Локальная модель (PyTorch + CUDA) ---
        if LLMService._model is not None and LLMService._tokenizer is not None:
            try:
                import torch  # type: ignore

                prompt = f"{system_prompt}\n\n{user_prompt}\n\nОтвет:\n"
                tokenizer = LLMService._tokenizer
                model = LLMService._model
                device = LLMService._device

                inputs = tokenizer(prompt, return_tensors="pt")
                inputs = {k: v.to(device) for k, v in inputs.items()}
                input_len = inputs["input_ids"].shape[1]

                max_new = int(getattr(settings, "LLM_MAX_NEW_TOKENS", 512))
                temperature = float(getattr(settings, "LLM_CHAT_TEMPERATURE", 0.7))
                top_p = float(getattr(settings, "LLM_CHAT_TOP_P", 0.9))

                eos_id = tokenizer.eos_token_id
                pad_id = tokenizer.pad_token_id or eos_id

                gen_kwargs = {
                    "max_new_tokens": max_new,
                    "do_sample": temperature > 0,
                    "pad_token_id": pad_id,
                    "eos_token_id": eos_id,
                }
                if temperature > 0:
                    gen_kwargs["temperature"] = temperature
                    gen_kwargs["top_p"] = top_p

                with torch.no_grad():
                    output_ids = model.generate(**inputs, **gen_kwargs)

                generated_ids = output_ids[0][input_len:]
                answer_text = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

                if answer_text:
                    return answer_text, rag_context
                logger.warning("[LLMService] Локальная модель вернула пустой ответ, пробуем Ollama")
            except Exception as exc:
                logger.exception("[LLMService] Ошибка локальной LLM: %s", exc)

        # --- Попытка 2: Ollama (локальная LLM на CPU) ---
        ollama_result = self._generate_with_ollama(system_prompt, user_prompt)
        if ollama_result:
            rag_context = f"{rag_context}\n\ngeneration_backend=ollama"
            return ollama_result, rag_context

        # --- Fallback 3: Сырые статьи ---
        if LLMService._model_load_error:
            rag_context = f"{rag_context}\n\nmodel_load_error={LLMService._model_load_error}"
        rag_context = f"{rag_context}\n\ngeneration_backend=rag_only"
        answer_text, _ = self._build_rag_response(question_text)
        return answer_text, rag_context

    def _retrieve_top_records(self, query: str, top_k: int) -> List[Tuple[ArticleRecord, float]]:
        q_tokens = _tokenize(query)
        if not q_tokens:
            return [(rec, 0.0) for rec in LLMService._records[:top_k]]

        q_counts = Counter(q_tokens)
        q_set = set(q_tokens)
        q_norm = _normalize_text(query)

        scored: List[Tuple[ArticleRecord, float]] = []
        for rec in LLMService._records:
            if not rec.tokens:
                continue
            overlap = q_set.intersection(rec.tokens)
            if not overlap:
                continue

            score = sum(self._idf.get(tok, 0.0) * (1.0 + math.log1p(q_counts[tok])) for tok in overlap)
            if q_norm and q_norm[:60] in _normalize_text(rec.description):
                score += 1.5
            if q_norm and q_norm[:60] in _normalize_text(rec.problem):
                score += 1.0
            score /= 1.0 + math.log1p(len(rec.tokens))
            scored.append((rec, score))

        scored.sort(key=lambda item: item[1], reverse=True)

        result: List[Tuple[ArticleRecord, float]] = []
        seen_numbers = set()
        for rec, score in scored:
            key = rec.article_numbers.strip().lower()
            if key in seen_numbers:
                continue
            seen_numbers.add(key)
            result.append((rec, score))
            if len(result) >= top_k:
                break
        return result

    def _generate_with_ollama(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        """
        Генерация ответа через Ollama (локальный LLM-сервер на CPU).
        Возвращает текст ответа или None если Ollama недоступна.
        """
        base_url = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        model_name = getattr(settings, "OLLAMA_MODEL", "qwen3:4b")
        temperature = float(getattr(settings, "LLM_CHAT_TEMPERATURE", 0.7))
        max_tokens = int(getattr(settings, "LLM_MAX_NEW_TOKENS", 512))

        url = f"{base_url}/api/chat"
        payload = json.dumps({
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt + " /no_think"},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "top_p": 0.9,
                "repeat_penalty": 1.3,
            },
        }).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
        )

        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            answer = data.get("message", {}).get("content", "").strip()
            if not answer:
                logger.warning("[Ollama] Пустой ответ от модели %s", model_name)
                return None

            # Qwen3 может обернуть ответ в <think>...</think> — убираем
            answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()

            logger.info("[Ollama] Ответ сгенерирован (%s, %d символов)", model_name, len(answer))
            return answer
        except urllib.error.URLError as exc:
            logger.warning("[Ollama] Недоступна (%s): %s", base_url, exc)
            return None
        except Exception as exc:
            logger.exception("[Ollama] Ошибка генерации: %s", exc)
            return None

    def _estimate_confidence(self, answer_text: str) -> float:
        if not answer_text or "Не удалось" in answer_text or "Ошибка" in answer_text:
            return 0.2
        if "Статья" in answer_text:
            return 0.85
        return 0.6
