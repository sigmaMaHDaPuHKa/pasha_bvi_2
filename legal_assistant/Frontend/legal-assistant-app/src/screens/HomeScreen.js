import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';

export default function HomeScreen({ navigation }) {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>Помощник по юридическим вопросам</Text>
      <Text style={styles.subtitle}>
        Получите первичную бесплатную юридическую консультацию по типовым ситуациям.
      </Text>

      <TouchableOpacity
        style={styles.buttonPrimary}
        onPress={() => navigation.navigate('NewQuestion')}
      >
        <Text style={styles.buttonText}>Задать вопрос</Text>
      </TouchableOpacity>

      <TouchableOpacity
        style={styles.buttonSecondary}
        onPress={() => navigation.navigate('History')}
      >
        <Text style={styles.buttonText}>История запросов</Text>
      </TouchableOpacity>

      <TouchableOpacity
        style={styles.linkButton}
        onPress={() => navigation.navigate('Profile')}
      >
        <Text style={styles.linkText}>Профиль и условия использования</Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 24,
    justifyContent: 'center',
    backgroundColor: '#f4f5fb',
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    marginBottom: 12,
    textAlign: 'center',
  },
  subtitle: {
    fontSize: 14,
    color: '#555',
    marginBottom: 32,
    textAlign: 'center',
  },
  buttonPrimary: {
    backgroundColor: '#1e88e5',
    paddingVertical: 14,
    borderRadius: 10,
    marginBottom: 16,
  },
  buttonSecondary: {
    backgroundColor: '#3949ab',
    paddingVertical: 14,
    borderRadius: 10,
    marginBottom: 16,
  },
  buttonText: {
    color: '#fff',
    textAlign: 'center',
    fontWeight: '600',
    fontSize: 16,
  },
  linkButton: {
    marginTop: 8,
  },
  linkText: {
    color: '#1e88e5',
    textAlign: 'center',
    textDecorationLine: 'underline',
  },
});

