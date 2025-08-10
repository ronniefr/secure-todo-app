// src/components/Dashboard.js
import React, { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useTodos } from '../contexts/TodoContext';
import TodoItem from './TodoItem';
import './Dashboard.css';

export default function Dashboard() {
  const [newTodo, setNewTodo] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editingText, setEditingText] = useState('');
  const { logout } = useAuth();
  const { todos, loading, error, addTodo, updateTodo } = useTodos();

  const handleAddTodo = async (e) => {
    e.preventDefault();
    if (!newTodo.trim()) return;
    
    try {
      await addTodo(newTodo.trim());
      setNewTodo('');
    } catch (err) {
      console.error('Failed to add todo:', err.message);
    }
  };

  const handleUpdateTodo = async (id) => {
    if (!editingText.trim()) return;
    
    try {
      await updateTodo(id, { task: editingText.trim() });
      setEditingId(null);
      setEditingText('');
    } catch (err) {
      console.error('Failed to update todo:', err.message);
    }
  };

  const startEditing = (todo) => {
    setEditingId(todo.id);
    setEditingText(todo.task);
  };

  if (loading) return <div className="loading">Loading todos...</div>;
  if (error) return <div className="error">Error: {error}</div>;

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Todo Dashboard</h1>
        <button onClick={logout} className="logout-btn">
          Logout
        </button>
      </header>

      <div className="todo-form-container">
        <form onSubmit={handleAddTodo} className="todo-form">
          <input
            type="text"
            value={newTodo}
            onChange={(e) => setNewTodo(e.target.value)}
            placeholder="Add a new todo..."
            className="todo-input"
          />
          <button type="submit" className="add-btn">
            Add
          </button>
        </form>
      </div>

      <div className="todos-container">
        {todos.length === 0 ? (
          <p className="no-todos">No todos yet. Add your first todo above!</p>
        ) : (
          <ul className="todos-list">
            {todos.map((todo) => (
              <li key={todo.id} className="todo-item">
                {editingId === todo.id ? (
                  <div className="edit-form">
                    <input
                      type="text"
                      value={editingText}
                      onChange={(e) => setEditingText(e.target.value)}
                      className="edit-input"
                      autoFocus
                    />
                    <button 
                      onClick={() => handleUpdateTodo(todo.id)}
                      className="save-btn"
                    >
                      Save
                    </button>
                    <button 
                      onClick={() => setEditingId(null)}
                      className="cancel-btn"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <TodoItem 
                    todo={todo} 
                    onStartEditing={startEditing}
                  />
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}