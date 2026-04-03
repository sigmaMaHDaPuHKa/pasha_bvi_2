import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, ActivityIndicator } from 'react-native';
import { getQuestionAnswer } from '../api/questions';
import { getToken } from '../storage/tokenStorage';

export default function AnswerScreen({ route }) {
  const { question } = route.params || {};
  const [answer, setAnswer] = useState(question?.answer || null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadAnswer = async () => {
      if (!question?.id) return;
      setLoading(true);
      try {
        const token = await getToken();
        if (!token) return;
        const data = await getQuestionAnswer(token, question.id);
        setAnswer(data);
      } catch (e) {
        // Оставляем preview-ответ, если полный еще недоступен
      } finally {
        setLoading(false);
      }
    };
    loadAnswer();
  }, [question?.id]);

  return (
    <ScrollView style={styles.container}>
      <Text style={styles.sectionTitle}>Ваш вопрос</Text>
      <Text style={styles.text}>{question?.text}</Text>

      {loading && (
        <View style={styles.loaderWrap}>
          <ActivityIndicator size="small" color="#1e88e5" />
        </View>
      )}

      {!answer && (
        <Text style={styles.info}>
          Ответ ещё не сформирован. Попробуйте обновить через несколько секунд в истории запросов.
        </Text>
      )}

      {answer && (
        <>
          <Text style={styles.sectionTitle}>Ответ</Text>
          <Text style={styles.text}>{answer.text}</Text>
        </>
      )}

      <Text style={styles.disclaimer}>
        Важно: предоставляемая информация носит справочный характер и не является индивидуальной
        юридической консультацией. В сложных или спорных ситуациях обратитесь к квалифицированному
        юристу.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
    backgroundColor: '#fff',
  },
  sectionTitle: {
    marginTop: 12,
    fontSize: 16,
    fontWeight: '600',
  },
  text: {
    marginTop: 4,
    fontSize: 14,
    color: '#333',
  },
  loaderWrap: {
    marginTop: 12,
  },
  info: {
    marginTop: 12,
    fontSize: 14,
    color: '#e65100',
  },
  disclaimer: {
    marginTop: 24,
    fontSize: 12,
    color: '#777',
  },
});

