import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import HomeScreen from './src/screens/HomeScreen';
import LoginScreen from './src/screens/LoginScreen';
import RegisterScreen from './src/screens/RegisterScreen';
import NewQuestionScreen from './src/screens/NewQuestionScreen';
import AnswerScreen from './src/screens/AnswerScreen';
import HistoryScreen from './src/screens/HistoryScreen';
import ProfileScreen from './src/screens/ProfileScreen';

const Stack = createNativeStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator initialRouteName="Login">
        <Stack.Screen
          name="Login"
          component={LoginScreen}
          options={{ title: 'Вход' }}
        />
        <Stack.Screen
          name="Register"
          component={RegisterScreen}
          options={{ title: 'Регистрация' }}
        />
        <Stack.Screen
          name="Home"
          component={HomeScreen}
          options={{ title: 'Юридический помощник' }}
        />
        <Stack.Screen
          name="NewQuestion"
          component={NewQuestionScreen}
          options={{ title: 'Новый запрос' }}
        />
        <Stack.Screen
          name="Answer"
          component={AnswerScreen}
          options={{ title: 'Ответ' }}
        />
        <Stack.Screen
          name="History"
          component={HistoryScreen}
          options={{ title: 'История запросов' }}
        />
        <Stack.Screen
          name="Profile"
          component={ProfileScreen}
          options={{ title: 'Профиль' }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
