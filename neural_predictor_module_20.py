#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
МОДУЛЬ 20: НЕЙРОСЕТЕВОЙ ПРЕДИКТОР
Quantum Dot Lab v5.1
Машинное обучение на истории расчётов
"""

import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
import json
from typing import Dict, List, Tuple
import pickle

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

class NeuralQDPredictor:
    """Нейросетевой предиктор для КТ"""
    
    def __init__(self, use_gpu=False):
        self.device = torch.device('cuda' if (use_gpu and torch.cuda.is_available()) else 'cpu') if TORCH_AVAILABLE else None
        self.model = None
        self.is_trained = False
        self.scaler = {'X_mean': None, 'X_std': None}
    
    def build_model(self):
        """Архитектура нейросети"""
        if not TORCH_AVAILABLE:
            return None
        
        class QDNet(nn.Module):
            def __init__(self):
                super().__init__()
                self.fc1 = nn.Linear(5, 128)
                self.fc2 = nn.Linear(128, 256)
                self.fc3 = nn.Linear(256, 128)
                self.fc4 = nn.Linear(128, 4)  # Eg, λ, QY, stability
                self.relu = nn.ReLU()
                self.dropout = nn.Dropout(0.2)
            
            def forward(self, x):
                x = self.relu(self.fc1(x))
                x = self.dropout(x)
                x = self.relu(self.fc2(x))
                x = self.dropout(x)
                x = self.relu(self.fc3(x))
                x = self.fc4(x)
                return x
        
        self.model = QDNet().to(self.device) if self.device else QDNet()
        return self.model
    
    def train_on_history(self, history_data: List[Dict], epochs: int = 50) -> float:
        """Обучение на истории расчётов"""
        if not TORCH_AVAILABLE or not self.model:
            return None
        
        X, y = [], []
        for rec in history_data:
            try:
                d = float(rec.get('diameter_nm', 2.5))
                t = float(rec.get('temperature_C', 25))
                c = float(rec.get('concentration_mM', 10))
                ph = float(rec.get('ph', 7))
                
                eg = float(rec.get('bandgap_eV', 2.35))
                wl = float(rec.get('wavelength_nm', 520))
                qy = float(rec.get('quantum_yield', 0.5))
                stab = float(rec.get('stability_hours', 100))
                
                X.append([d, t, c, ph, 1.0])
                y.append([eg, wl, qy, stab])
            except:
                continue
        
        if len(X) < 10:
            return None
        
        X = np.array(X)
        self.scaler['X_mean'] = X.mean(axis=0)
        self.scaler['X_std'] = X.std(axis=0) + 1e-8
        X = (X - self.scaler['X_mean']) / self.scaler['X_std']
        
        X_tensor = torch.tensor(X, dtype=torch.float32).to(self.device) if self.device else torch.tensor(X, dtype=torch.float32)
        y_tensor = torch.tensor(y, dtype=torch.float32).to(self.device) if self.device else torch.tensor(y, dtype=torch.float32)
        
        optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        criterion = nn.MSELoss()
        
        for epoch in range(epochs):
            optimizer.zero_grad()
            outputs = self.model(X_tensor)
            loss = criterion(outputs, y_tensor)
            loss.backward()
            optimizer.step()
        
        self.is_trained = True
        return float(loss.item())
    
    def predict(self, d: float, t: float, c: float, ph: float) -> Dict:
        """Предсказание свойств"""
        if not self.is_trained or not TORCH_AVAILABLE:
            return None
        
        x = np.array([[d, t, c, ph, 1.0]])
        x = (x - self.scaler['X_mean']) / self.scaler['X_std']
        x_tensor = torch.tensor(x, dtype=torch.float32).to(self.device) if self.device else torch.tensor(x, dtype=torch.float32)
        
        with torch.no_grad():
            outputs = self.model(x_tensor)
        
        eg, wl, qy, stab = outputs[0].cpu().numpy() if self.device else outputs[0].numpy()
        
        return {
            'bandgap_eV': float(np.clip(eg, 1.5, 3.5)),
            'wavelength_nm': float(np.clip(wl, 400, 700)),
            'quantum_yield': float(np.clip(qy, 0, 1)),
            'stability_hours': float(max(1, stab)),
        }
    
    def save_model(self, path: str):
        """Сохранение модели"""
        if self.model:
            torch.save({
                'model_state': self.model.state_dict(),
                'scaler': self.scaler,
            }, path)
    
    def load_model(self, path: str):
        """Загрузка модели"""
        if not TORCH_AVAILABLE:
            return
        checkpoint = torch.load(path)
        self.model.load_state_dict(checkpoint['model_state'])
        self.scaler = checkpoint['scaler']
        self.is_trained = True

class NeuralPredictorWindow(tk.Toplevel):
    """Окно нейросетевого предиктора"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🧠 Модуль 20: Нейросетевой предиктор")
        self.geometry("1000x700")
        self.configure(bg='#0a0a0a')
        
        self.predictor = NeuralQDPredictor() if TORCH_AVAILABLE else None
        if self.predictor:
            self.predictor.build_model()
        
        self.setup_ui()
    
    def setup_ui(self):
        # Обучение
        frame_train = ttk.LabelFrame(self, text="📚 Обучение", padding=15)
        frame_train.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(frame_train, text="Эпохи:").pack(side=tk.LEFT, padx=5)
        self.epochs_var = tk.IntVar(value=50)
        ttk.Spinbox(frame_train, from_=10, to=500, textvariable=self.epochs_var, width=10).pack(side=tk.LEFT, padx=5)
        
        tk.Button(frame_train, text="🎓 ОБУЧИТЬ", command=self.train,
                 bg='#9b59b6', fg='white', relief=tk.FLAT, font=('Segoe UI', 10, 'bold')).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        
        # Предсказание
        frame_pred = ttk.LabelFrame(self, text="🔮 Предсказание", padding=15)
        frame_pred.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(frame_pred, text="D (нм):").pack(side=tk.LEFT, padx=5)
        self.pred_d = tk.DoubleVar(value=3.0)
        ttk.Entry(frame_pred, textvariable=self.pred_d, width=8).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(frame_pred, text="T (°C):").pack(side=tk.LEFT, padx=5)
        self.pred_t = tk.DoubleVar(value=25)
        ttk.Entry(frame_pred, textvariable=self.pred_t, width=8).pack(side=tk.LEFT, padx=5)
        
        tk.Button(frame_pred, text="▶ ПРЕДСКАЗАТЬ", command=self.predict,
                 bg='#00aaff', fg='white', relief=tk.FLAT).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        
        # Результаты
        self.results_text = tk.Text(self, height=25, bg='#1a1a1a', fg='#00ff88',
                                    font=('Consolas', 10), wrap=tk.WORD)
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def train(self):
        if not TORCH_AVAILABLE:
            messagebox.showerror("Ошибка", "PyTorch не установлен")
            return
        
        # Симуляция обучения
        history = [
            {'diameter_nm': 2.5, 'temperature_C': 25, 'concentration_mM': 10, 'ph': 7,
             'bandgap_eV': 2.6, 'wavelength_nm': 475, 'quantum_yield': 0.7, 'stability_hours': 200},
            {'diameter_nm': 3.5, 'temperature_C': 25, 'concentration_mM': 10, 'ph': 7,
             'bandgap_eV': 2.3, 'wavelength_nm': 540, 'quantum_yield': 0.8, 'stability_hours': 300},
        ]
        
        loss = self.predictor.train_on_history(history, self.epochs_var.get())
        
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0, f"✅ Обучение завершено\nLoss: {loss:.6f}")
    
    def predict(self):
        if not self.predictor or not self.predictor.is_trained:
            messagebox.showwarning("Предупреждение", "Сначала обучите модель")
            return
        
        result = self.predictor.predict(
            self.pred_d.get(),
            self.pred_t.get(),
            10.0, 7.0
        )
        
        if result:
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(1.0,
                f"🔮 ПРЕДСКАЗАНИЕ НЕЙРОСЕТИ\n"
                f"{'='*40}\n"
                f"Eg: {result['bandgap_eV']:.3f} эВ\n"
                f"λ: {result['wavelength_nm']:.1f} нм\n"
                f"QY: {result['quantum_yield']:.1%}\n"
                f"Стабильность: {result['stability_hours']:.0f} ч\n")
