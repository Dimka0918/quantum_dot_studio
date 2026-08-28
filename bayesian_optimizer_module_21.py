#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
МОДУЛЬ 21: БАЙЕСОВСКАЯ ОПТИМИЗАЦИЯ
Quantum Dot Lab v5.1
Мультикритериальная оптимизация Парето
"""

import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from typing import Dict, List, Tuple

class BayesianOptimizer:
    """Байесовская оптимизация с ожиданием улучшения"""
    
    def __init__(self):
        self.history = []
        self.pareto_front = []
    
    def objective_multi_criteria(self, d: float, t: float, c: float, ph: float) -> Dict:
        """Многокритериальная функция приспособленности"""
        # Симуляция расчётов
        qy = 0.5 * (1 - np.exp(-d/2)) * (1 - (t-25)**2/1000)
        stab = 200 * np.exp(-np.abs(t-50)/50)
        wl = 1240 / (2.35 + 3.5/(d**2))
        
        return {
            'qy': float(qy),
            'stability': float(stab),
            'wavelength': float(wl),
            'd': d, 't': t, 'c': c, 'ph': ph,
        }
    
    def optimize(self, n_iterations: int = 50) -> Dict:
        """Запуск оптимизации"""
        self.history = []
        
        # Начальные точки
        initial_points = [
            {'d': 2.5, 't': 25, 'c': 10, 'ph': 7},
            {'d': 3.5, 't': 30, 'c': 15, 'ph': 7},
            {'d': 4.5, 't': 35, 'c': 20, 'ph': 7},
        ]
        
        for point in initial_points:
            result = self.objective_multi_criteria(point['d'], point['t'], point['c'], point['ph'])
            self.history.append(result)
        
        # Итеративная оптимизация
        for iteration in range(n_iterations):
            # Случайный поиск (вместо Гауссова процесса для простоты)
            d = np.random.uniform(1.5, 8)
            t = np.random.uniform(20, 60)
            c = np.random.uniform(5, 30)
            ph = 7.0
            
            result = self.objective_multi_criteria(d, t, c, ph)
            self.history.append(result)
        
        # Построение фронта Парето
        self.pareto_front = self._find_pareto_front()
        
        best = max(self.history, key=lambda x: x['qy'])
        
        return {
            'best_diameter': float(best['d']),
            'best_temperature': float(best['t']),
            'best_qy': float(best['qy']),
            'best_stability': float(best['stability']),
            'pareto_points': len(self.pareto_front),
            'history_size': len(self.history),
        }
    
    def _find_pareto_front(self) -> List[Dict]:
        """Нахождение фронта Парето"""
        pareto = []
        for point in self.history:
            dominated = False
            for other in self.history:
                if (other['qy'] >= point['qy'] and 
                    other['stability'] >= point['stability'] and
                    (other['qy'] > point['qy'] or other['stability'] > point['stability'])):
                    dominated = True
                    break
            if not dominated:
                pareto.append(point)
        return pareto

class BayesianOptimizerWindow(tk.Toplevel):
    """Окно Байесовской оптимизации"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🎯 Модуль 21: Байесовская оптимизация")
        self.geometry("1200x800")
        self.configure(bg='#0a0a0a')
        
        self.optimizer = BayesianOptimizer()
        self.setup_ui()
    
    def setup_ui(self):
        frame_ctrl = ttk.LabelFrame(self, text="⚙️ Параметры", padding=15)
        frame_ctrl.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(frame_ctrl, text="Итераций:").pack(side=tk.LEFT, padx=5)
        self.iters_var = tk.IntVar(value=50)
        ttk.Spinbox(frame_ctrl, from_=10, to=500, textvariable=self.iters_var, width=10).pack(side=tk.LEFT, padx=5)
        
        tk.Button(frame_ctrl, text="▶ ОПТИМИЗИРОВАТЬ", command=self.run_optimization,
                 bg='#e74c3c', fg='white', relief=tk.FLAT, font=('Segoe UI', 11, 'bold')).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        
        # Вкладки результатов
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Результаты
        frame_res = ttk.Frame(notebook)
        notebook.add(frame_res, text="📊 Результаты")
        self.results_text = tk.Text(frame_res, height=20, bg='#1a1a1a', fg='#00ff88',
                                    font=('Consolas', 9), wrap=tk.WORD)
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Фронт Парето
        frame_graph = ttk.Frame(notebook)
        notebook.add(frame_graph, text="📈 Фронт Парето")
        self.fig = Figure(figsize=(8, 6), facecolor='#1a1a1a', dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, frame_graph)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def run_optimization(self):
        result = self.optimizer.optimize(self.iters_var.get())
        
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0,
            f"✅ ОПТИМИЗАЦИЯ ЗАВЕРШЕНА\n"
            f"{'='*40}\n"
            f"Оптимальный D: {result['best_diameter']:.2f} нм\n"
            f"Оптимальная T: {result['best_temperature']:.1f} °C\n"
            f"Максимальный QY: {result['best_qy']:.1%}\n"
            f"Стабильность: {result['best_stability']:.0f} ч\n"
            f"\nПункты на фронте Парето: {result['pareto_points']}\n"
            f"Итого вычислений: {result['history_size']}\n")
        
        # Визуализация фронта Парето
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        qy_vals = [p['qy'] for p in self.optimizer.pareto_front]
        stab_vals = [p['stability'] for p in self.optimizer.pareto_front]
        
        ax.scatter(qy_vals, stab_vals, s=100, c='red', alpha=0.7, label='Парето фронт')
        ax.plot(qy_vals, stab_vals, 'r--', alpha=0.5)
        
        # Все точки
        all_qy = [p['qy'] for p in self.optimizer.history]
        all_stab = [p['stability'] for p in self.optimizer.history]
        ax.scatter(all_qy, all_stab, s=30, c='blue', alpha=0.3, label='Все точки')
        
        ax.set_xlabel('QY', color='white')
        ax.set_ylabel('Стабильность (ч)', color='white')
        ax.set_title('Фронт Парето', color='white', fontsize=12)
        ax.set_facecolor('#2d2d2d')
        ax.tick_params(colors='white')
        ax.legend(facecolor='#2d2d2d', labelcolor='white')
        ax.grid(True, alpha=0.2, color='white')
        
        self.fig.tight_layout()
        self.canvas.draw()
