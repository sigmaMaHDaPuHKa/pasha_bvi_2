import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { createQuestion } from '../api/questions';
import { getToken } from '../storage/tokenStorage';

export default function NewQuestionScreen({ navigation }) {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);

  const onSend = async () => {
    if (!text.trim()) {
      Alert.alert('Ошибка', 'Опишите вашу ситуацию');
      return;
    }

    try {
      setLoading(true);
      const token = await getToken();
      if (!token) {
        Alert.alert('Ошибка', 'Требуется войти в систему');
        navigation.replace('Login');
        return;
      }

      const question = await createQuestion(token, { text: text.trim() });
      navigation.navigate('Answer', { question });
    } catch (e) {
      Alert.alert('Ошибка', 'Не удалось отправить запрос. Проверьте подключение к серверу.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.label}>Опишите вашу юридическую проблему</Text>
      <TextInput
        style={styles.input}
        multiline
        placeholder="Например: Работодатель задерживает зарплату уже 2 месяца..."
        value={text}
        onChangeText={setText}
      />

      <TouchableOpacity
        style={[styles.button, loading && { opacity: 0.7 }]}
        onPress={onSend}
        disabled={loading}
      >
        {loading ? (
          <ActivityIndicator color="#fff" />
        ) : (
          <Text style={styles.buttonText}>Отправить запрос</Text>
        )}
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
    backgroundColor: '#fff',
  },
  label: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 8,
  },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 10,
    padding: 12,
    textAlignVertical: 'top',
    marginBottom: 16,
  },
  button: {
    backgroundColor: '#1e88e5',
    paddingVertical: 14,
    borderRadius: 10,
  },
  buttonText: {
    color: '#fff',
    textAlign: 'center',
    fontWeight: '600',
    fontSize: 16,
  },
});

