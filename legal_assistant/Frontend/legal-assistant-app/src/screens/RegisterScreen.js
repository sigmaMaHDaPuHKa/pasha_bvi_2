import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Alert,
  ScrollView,
} from 'react-native';
import { registerUser } from '../api/auth';

export default function RegisterScreen({ navigation }) {
  const [form, setForm] = useState({
    username: '',
    email: '',
    password: '',
    password_confirm: '',
  });

  const onChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const onRegister = async () => {
    if (!form.username || !form.password || !form.password_confirm) {
      Alert.alert('Ошибка', 'Заполните обязательные поля');
      return;
    }
    if (form.password !== form.password_confirm) {
      Alert.alert('Ошибка', 'Пароли не совпадают');
      return;
    }
    if (form.password.length < 8) {
      Alert.alert('Ошибка', 'Пароль должен содержать минимум 8 символов');
      return;
    }

    try {
      console.log('[Register] Отправка данных регистрации:', { 
        username: form.username, 
        email: form.email,
        password_length: form.password.length 
      });
      
      const data = await registerUser({
        username: form.username,
        email: form.email || '',
        password: form.password,
        password_confirm: form.password_confirm,
      });
      
      console.log('[Register] Ответ сервера:', data);
      
      if (data.token) {
        Alert.alert('Успех', 'Регистрация прошла успешно! Теперь войдите.', [
          { text: 'OK', onPress: () => navigation.goBack() },
        ]);
      } else {
        Alert.alert('Успех', 'Регистрация прошла успешно. Теперь войдите.');
        navigation.goBack();
      }
    } catch (e) {
      console.error('[Register] Ошибка регистрации:', e);
      
      let errorMessage = 'Не удалось зарегистрироваться';
      
      if (e.message) {
        errorMessage = e.message;
      } else if (e.data) {
        // Обработка ошибок валидации от Django
        if (e.data.username) {
          errorMessage = `Имя пользователя: ${Array.isArray(e.data.username) ? e.data.username[0] : e.data.username}`;
        } else if (e.data.email) {
          errorMessage = `Email: ${Array.isArray(e.data.email) ? e.data.email[0] : e.data.email}`;
        } else if (e.data.password) {
          errorMessage = `Пароль: ${Array.isArray(e.data.password) ? e.data.password[0] : e.data.password}`;
        } else if (e.data.non_field_errors) {
          errorMessage = Array.isArray(e.data.non_field_errors) ? e.data.non_field_errors[0] : e.data.non_field_errors;
        } else if (typeof e.data === 'object') {
          errorMessage = JSON.stringify(e.data);
        }
      }
      
      Alert.alert('Ошибка регистрации', errorMessage);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Регистрация</Text>

      <TextInput
        style={styles.input}
        placeholder="Имя пользователя"
        autoCapitalize="none"
        value={form.username}
        onChangeText={(text) => onChange('username', text)}
      />

      <TextInput
        style={styles.input}
        placeholder="E-mail (необязательно)"
        keyboardType="email-address"
        autoCapitalize="none"
        value={form.email}
        onChangeText={(text) => onChange('email', text)}
      />

      <TextInput
        style={styles.input}
        placeholder="Пароль (мин. 8 символов)"
        secureTextEntry
        value={form.password}
        onChangeText={(text) => onChange('password', text)}
      />

      <TextInput
        style={styles.input}
        placeholder="Подтверждение пароля"
        secureTextEntry
        value={form.password_confirm}
        onChangeText={(text) => onChange('password_confirm', text)}
      />

      <Text style={styles.disclaimer}>
        Регистрируясь, вы подтверждаете, что понимаете: предоставляемая приложением информация носит
        справочный характер и не является индивидуальной юридической консультацией. В сложных
        ситуациях необходимо обратиться к квалифицированному юристу.
      </Text>

      <TouchableOpacity style={styles.button} onPress={onRegister}>
        <Text style={styles.buttonText}>Зарегистрироваться</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 24,
    backgroundColor: '#f4f5fb',
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    marginBottom: 24,
    textAlign: 'center',
  },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginBottom: 12,
    backgroundColor: '#fff',
  },
  disclaimer: {
    fontSize: 12,
    color: '#555',
    marginVertical: 12,
  },
  button: {
    backgroundColor: '#1e88e5',
    paddingVertical: 14,
    borderRadius: 10,
    marginTop: 8,
    marginBottom: 32,
  },
  buttonText: {
    color: '#fff',
    textAlign: 'center',
    fontWeight: '600',
    fontSize: 16,
  },
});

