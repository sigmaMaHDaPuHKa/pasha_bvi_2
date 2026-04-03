import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, ActivityIndicator, TouchableOpacity, Alert } from 'react-native';
import { getProfile } from '../api/profile';
import { getToken, removeToken } from '../storage/tokenStorage';

export default function ProfileScreen({ navigation }) {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const token = await getToken();
        if (!token) {
          navigation.replace('Login');
          return;
        }
        const data = await getProfile(token);
        setProfile(data[0] || null);
      } catch (e) {
        Alert.alert('Ошибка', 'Не удалось загрузить профиль.');
      } finally {
        setLoading(false);
      }
    };
    const unsubscribe = navigation.addListener('focus', load);
    return unsubscribe;
  }, [navigation]);

  const onLogout = async () => {
    await removeToken();
    navigation.reset({
      index: 0,
      routes: [{ name: 'Login' }],
    });
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#1e88e5" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Профиль пользователя</Text>

      {profile ? (
        <>
          <Text style={styles.text}>Телефон: {profile.phone || 'не указан'}</Text>
        </>
      ) : (
        <Text style={styles.text}>Профиль ещё не заполнен.</Text>
      )}

      <Text style={styles.disclaimer}>
        Важно: все ответы системы предназначены для первичной ориентации и не заменяют консультацию
        с квалифицированным юристом. Судебная практика может быть неоднородной.
      </Text>

      <TouchableOpacity style={styles.logoutButton} onPress={onLogout}>
        <Text style={styles.logoutText}>Выйти</Text>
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
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  title: {
    fontSize: 20,
    fontWeight: '700',
    marginBottom: 16,
  },
  text: {
    fontSize: 14,
    marginBottom: 8,
  },
  disclaimer: {
    marginTop: 16,
    fontSize: 12,
    color: '#777',
  },
  logoutButton: {
    marginTop: 24,
    paddingVertical: 12,
    borderRadius: 10,
    backgroundColor: '#e53935',
  },
  logoutText: {
    color: '#fff',
    textAlign: 'center',
    fontWeight: '600',
  },
});

