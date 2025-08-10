// src/contexts/TodoContext.js
import React, { createContext, useContext, useReducer, useEffect } from 'react';
import api from '../utils/api';

const TodoContext = createContext();

const todoReducer = (state, action) => {
  switch (action.type) {
    case 'SET_TODOS':
      return { ...state, todos: action.payload, loading: false };
    case 'ADD_TODO':
      return { ...state, todos: [...state.todos, action.payload] };
    case 'UPDATE_TODO':
      return {
        ...state,
        todos: state.todos.map(todo =>
          todo.id === action.payload.id ? action.payload : todo
        )
      };
    case 'DELETE_TODO':
      return {
        ...state,
        todos: state.todos.filter(todo => todo.id !== action.payload)
      };
    case 'SET_LOADING':
      return { ...state, loading: action.payload };
    case 'SET_ERROR':
      return { ...state, error: action.payload, loading: false };
    default:
      return state;
  }
};

export function useTodos() {
  return useContext(TodoContext);
}

export function TodoProvider({ children }) {
  const [state, dispatch] = useReducer(todoReducer, {
    todos: [],
    loading: true,
    error: null
  });

  useEffect(() => {
    fetchTodos();
  }, []);

  const fetchTodos = async () => {
    try {
      dispatch({ type: 'SET_LOADING', payload: true });
      const response = await api.get('/todos');
      dispatch({ type: 'SET_TODOS', payload: response.data });
    } catch (err) {
      dispatch({ 
        type: 'SET_ERROR', 
        payload: err.response?.data?.detail || 'Failed to fetch todos' 
      });
    }
  };

  const addTodo = async (task) => {
    try {
      const response = await api.post('/todos', { task });
      dispatch({ type: 'ADD_TODO', payload: response.data });
      return response.data;
    } catch (err) {
      throw new Error(err.response?.data?.detail || 'Failed to add todo');
    }
  };

  const updateTodo = async (id, updates) => {
    try {
      const response = await api.put(`/todos/${id}`, updates);
      dispatch({ type: 'UPDATE_TODO', payload: response.data });
      return response.data;
    } catch (err) {
      throw new Error(err.response?.data?.detail || 'Failed to update todo');
    }
  };

  const deleteTodo = async (id) => {
    try {
      await api.delete(`/todos/${id}`);
      dispatch({ type: 'DELETE_TODO', payload: id });
    } catch (err) {
      throw new Error(err.response?.data?.detail || 'Failed to delete todo');
    }
  };

  const toggleComplete = async (todo) => {
    try {
      const updatedTodo = { ...todo, completed: !todo.completed };
      const response = await api.put(`/todos/${todo.id}`, {
        completed: updatedTodo.completed
      });
      dispatch({ type: 'UPDATE_TODO', payload: response.data });
    } catch (err) {
      throw new Error(err.response?.data?.detail || 'Failed to update todo');
    }
  };

  const value = {
    todos: state.todos,
    loading: state.loading,
    error: state.error,
    fetchTodos,
    addTodo,
    updateTodo,
    deleteTodo,
    toggleComplete
  };

  return (
    <TodoContext.Provider value={value}>
      {children}
    </TodoContext.Provider>
  );
}