// src/components/TodoItem.js
import React from 'react';
import { useTodos } from '../contexts/TodoContext';
import './TodoItem.css';

export default function TodoItem({ todo, onStartEditing }) {
  const { toggleComplete, deleteTodo } = useTodos();

  const handleDelete = async () => {
    if (window.confirm('Are you sure you want to delete this todo?')) {
      try {
        await deleteTodo(todo.id);
      } catch (err) {
        console.error('Failed to delete todo:', err.message);
      }
    }
  };

  return (
    <div className={`todo-item-content ${todo.completed ? 'completed' : ''}`}>
      <input
        type="checkbox"
        checked={todo.completed}
        onChange={() => toggleComplete(todo)}
        className="todo-checkbox"
      />
      <span className="todo-text">{todo.task}</span>
      <div className="todo-actions">
        <button 
          onClick={() => onStartEditing(todo)}
          className="edit-btn"
        >
          Edit
        </button>
        <button 
          onClick={handleDelete}
          className="delete-btn"
        >
          Delete
        </button>
      </div>
    </div>
  );
}