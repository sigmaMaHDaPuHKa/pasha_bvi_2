import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { getQuestions } from '../api/questions';
import { getToken } from '../storage/tokenStorage';

export default function HistoryScreen({ navigation }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const token = await getToken();
        if (!token) {
          Alert.alert('Ошибка', 'Требуется войти в систему');
          navigation.replace('Login');
          return;
        }
        const data = await getQuestions(token, 'ordering=-created_at');
        setItems(data);
      } catch (e) {
        Alert.alert('Ошибка', 'Не удалось загрузить историю запросов.');
      } finally {
        setLoading(false);
      }
    };
    const unsubscribe = navigation.addListener('focus', load);
    return unsubscribe;
  }, [navigation]);

  const renderItem = ({ item }) => (
    <TouchableOpacity
      style={styles.item}
      onPress={() => navigation.navigate('Answer', { question: item })}
    >
      <Text style={styles.itemText} numberOfLines={2}>
        {item.text}
      </Text>
      <Text style={styles.itemMeta}>
        Статус: {item.status === 'answered' ? 'Отвечен' : item.status}
      </Text>
    </TouchableOpacity>
  );

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#1e88e5" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {items.length === 0 ? (
        <Text style={styles.empty}>История запросов пуста.</Text>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(item) => String(item.id)}
          renderItem={renderItem}
        />
      )}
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
  empty: {
    textAlign: 'center',
    marginTop: 20,
    color: '#777',
  },
  item: {
    padding: 12,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: '#eee',
    marginBottom: 10,
    backgroundColor: '#fafafa',
  },
  itemText: {
    fontSize: 14,
    marginBottom: 4,
  },
  itemMeta: {
    fontSize: 12,
    color: '#777',
  },
});

