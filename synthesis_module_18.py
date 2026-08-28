#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
МОДУЛЬ 18: СИНТЕЗ И КИНЕТИКА ГОРЯЧЕГО ВПРЫСКА
Quantum Dot Lab v5.1
Симуляция реального синтеза с кинетикой роста, контролем температуры и параметров
"""

import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime
import json
from dataclasses import dataclass
from typing import Dict, List

# ============================================================
# ДАННЫЕ
# ============================================================

@dataclass
class Precursor:
    """Представление прекурсора"""
    name: str
    formula: str
    molar_mass: float
    decomposition_temp_C: float
    solubility_ug_ml: float
    comment: str = ""

class PrecursorDatabase:
    """База данных прекурсоров для перовскитов"""
    
    PRECURSORS = {
        'PbBr2': Precursor('Свинец(II) бромид', 'PbBr2', 367.0, 550, 500, 'Источник Pb и Br'),
        'PbI2': Precursor('Свинец(II) иодид', 'PbI2', 461.0, 400, 300, 'Для красных КТ'),
        'Cs2CO3': Precursor('Карбонат цезия', 'Cs2CO3', 325.8, 410, 1000, 'Источник Cs'),
        'CsBr': Precursor('Бромид цезия', 'CsBr', 212.8, 730, 2000, 'Cs + Br'),
    }
    
    @classmethod
    def get_all_names(cls):
        return list(cls.PRECURSORS.keys())

# ============================================================
# ФИЗИКА СИНТЕЗА
# ============================================================

class HotInjectionSynthesis:
    """Модель горячего впрыска (Hot Injection)"""
    
    def hot_injection_kinetics(self,
                               precursor_conc_M: float,
                               injection_temp_C: float,
                               growth_temp_C: float,
                               growth_time_min: float,
                               heating_rate_C_min: float = 10.0) -> Dict:
        """
        Расчёт кинетики горячего впрыска
        
        Этапы:
        1. Нагрев матрицы до T_inj
        2. Впрыск прекурсоров
        3. Рост КТ при T_growth
        4. Охлаждение
        """
        
        # ФАЗА 1: НАГРЕВ
        heating_time_s = (injection_temp_C - 20) / heating_rate_C_min * 60
        
        # ФАЗА 2-3: ВПРЫСК И РОСТ
        T_inj_K = injection_temp_C + 273.15
        T_growth_K = growth_temp_C + 273.15
        
        # Константа разложения (Аррениус)
        Ea_decomp = 80.0  # кДж/моль
        A_ref = 1e5  # с^-1
        k_growth = A_ref * np.exp(-70.0 * 1000 / (8.314 * T_growth_K))
        
        # Параметры роста
        d_initial = 1.5  # нм
        growth_rate = 0.02 * (growth_temp_C - 100) * np.sqrt(precursor_conc_M)
        growth_rate = np.clip(growth_rate, 0.01, 0.5)
        
        d_final = d_initial + growth_rate * growth_time_min
        d_final = np.clip(d_final, 1.5, 20.0)
        
        # Качество синтеза
        crystallinity = min(0.98, 0.5 + 0.48 * (1 - np.exp(-growth_time_min / 5)))
        yield_factor = min(0.95, 0.6 + 0.35 * crystallinity)
        
        # Температурный профиль
        t_profile, T_profile, d_profile = self._build_temperature_profile(
            heating_time_s, injection_temp_C, growth_temp_C,
            growth_time_min, d_initial, growth_rate
        )
        
        return {
            'timeline_s': t_profile,
            'temperature_C': T_profile,
            'diameter_nm': d_profile,
            'final_diameter_nm': float(d_final),
            'growth_rate_nm_min': float(growth_rate),
            'crystallinity': float(crystallinity),
            'yield_percent': float(yield_factor * 100),
            'heating_time_s': float(heating_time_s),
            'total_time_min': float((heating_time_s + growth_time_min * 60 + 600) / 60),
        }
    
    def _build_temperature_profile(self, heating_time_s, T_inj, T_growth,
                                   growth_time_min, d_init, growth_rate):
        """Построение температурного профиля"""
        t_profile, T_profile, d_profile = [], [], []
        
        # Нагрев
        for t in np.linspace(0, heating_time_s, 50):
            t_profile.append(float(t))
            T_profile.append(20 + (T_inj - 20) * t / heating_time_s)
            d_profile.append(0)
        
        # Рост
        growth_time_s = growth_time_min * 60
        for t in np.linspace(0, growth_time_s, 100):
            t_profile.append(float(heating_time_s + t))
            T_profile.append(T_growth)
            d_profile.append(d_init + growth_rate * (t / 60))
        
        # Охлаждение
        for t in np.linspace(0, 600, 50):
            t_profile.append(float(heating_time_s + growth_time_s + t))
            T = T_growth - (T_growth - 50) * t / 600
            T_profile.append(T)
            d_profile.append(d_init + growth_rate * growth_time_min)
        
        return t_profile, T_profile, d_profile


class LaMarKinetics:
    """Классическая модель Ла Мера"""
    
    @staticmethod
    def simulate_lamer_model(c0_M: float, k_nuc: float, k_growth: float,
                            t_max_min: float, temp_C: float = 200) -> Dict:
        """
        Три фазы: инкубация → нуклеация → рост
        """
        
        T_K = temp_C + 273.15
        k_nuc_T = k_nuc * np.exp(-25000 / 8.314 / T_K)
        k_growth_T = k_growth * np.exp(-15000 / 8.314 / T_K)
        
        c_crit = 1.1 * c0_M
        t_induction = max(0.01, min(5, -np.log(1 - (c_crit - c0_M) / c0_M) / (k_nuc_T * c0_M)))
        
        # Симуляция
        dt = 0.01
        n_steps = int(t_max_min / dt)
        t = np.linspace(0, t_max_min, n_steps)
        c, N, d = np.zeros(n_steps), np.zeros(n_steps), np.zeros(n_steps)
        c[0] = c0_M
        
        for i in range(1, n_steps):
            ti = t[i]
            if ti < t_induction:
                c[i], N[i], d[i] = c0_M, 0, 0
            else:
                tau = (ti - t_induction) / (t_max_min - t_induction)
                N[i] = k_nuc_T * c0_M * (t_max_min - t_induction) * np.exp(-(tau - 0.2)**2 / 0.1)
                c[i] = max(0, c[i-1] - k_growth_T * N[i] * c[i-1] * dt)
                d[i] = 1.5 + (c0_M - c[i]) / max(N[i], 1e-10) * 0.5
        
        idx_max = np.argmax(N)
        t_nuc_end = t[idx_max] if len(np.where(N > 0.9 * np.max(N))[0]) > 0 else t_induction
        
        return {
            'time_min': t.tolist(),
            'concentration_M': c.tolist(),
            'particle_count': N.tolist(),
            'diameter_nm': d.tolist(),
            'induction_time_min': float(t_induction),
            'nucleation_time_min': float(t_nuc_end - t_induction),
            'max_particles': float(np.max(N)),
            'final_diameter_nm': float(d[-1]),
        }


# ============================================================
# UI
# ============================================================

class SynthesisWindow(tk.Toplevel):
    """Окно модуля 18"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🧪 Модуль 18: Синтез и кинетика")
        self.geometry("1200x800")
        self.configure(bg='#0a0a0a')
        self.setup_ui()
    
    def setup_ui(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладка 1: Горячий впрыск
        frame1 = ttk.Frame(notebook)
        notebook.add(frame1, text="🔥 Горячий впрыск")
        self.setup_hot_injection_tab(frame1)
        
        # Вкладка 2: Ла Мер
        frame2 = ttk.Frame(notebook)
        notebook.add(frame2, text="📈 Ла Мер")
        self.setup_lamer_tab(frame2)
    
    def setup_hot_injection_tab(self, parent):
        left = ttk.LabelFrame(parent, text="⚙️ Параметры", padding=15)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # Концентрация
        ttk.Label(left, text="Концентрация (М):").pack(pady=5)
        self.conc_var = tk.DoubleVar(value=0.2)
        ttk.Scale(left, from_=0.05, to=1.0, variable=self.conc_var, orient='horizontal', length=200).pack()
        
        # Температура инъекции
        ttk.Label(left, text="Т инъекции (°C):").pack(pady=5)
        self.inj_temp_var = tk.DoubleVar(value=180)
        ttk.Scale(left, from_=100, to=250, variable=self.inj_temp_var, orient='horizontal', length=200).pack()
        
        # Температура роста
        ttk.Label(left, text="Т роста (°C):").pack(pady=5)
        self.growth_temp_var = tk.DoubleVar(value=210)
        ttk.Scale(left, from_=100, to=280, variable=self.growth_temp_var, orient='horizontal', length=200).pack()
        
        # Время роста
        ttk.Label(left, text="Время роста (мин):").pack(pady=5)
        self.growth_time_var = tk.DoubleVar(value=5)
        ttk.Scale(left, from_=1, to=60, variable=self.growth_time_var, orient='horizontal', length=200).pack()
        
        tk.Button(left, text="▶ СИМУЛИРОВАТЬ", command=self.run_hot_injection,
                 bg='#ff6b35', fg='white', font=('Segoe UI', 11, 'bold'), height=2, relief=tk.FLAT).pack(fill=tk.X, pady=10)
        
        # Графики
        right = ttk.Frame(parent)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.fig_hi = Figure(figsize=(7, 6), facecolor='#1a1a1a', dpi=100)
        self.canvas_hi = FigureCanvasTkAgg(self.fig_hi, right)
        self.canvas_hi.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_lamer_tab(self, parent):
        left = ttk.LabelFrame(parent, text="⚙️ Параметры", padding=15)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Label(left, text="Начальная конц. (М):").pack(pady=5)
        self.lamer_c0_var = tk.DoubleVar(value=0.3)
        ttk.Scale(left, from_=0.1, to=1.0, variable=self.lamer_c0_var, orient='horizontal', length=200).pack()
        
        ttk.Label(left, text="Время (мин):").pack(pady=5)
        self.lamer_time_var = tk.DoubleVar(value=30)
        ttk.Scale(left, from_=1, to=120, variable=self.lamer_time_var, orient='horizontal', length=200).pack()
        
        tk.Button(left, text="▶ СИМУЛИРОВАТЬ", command=self.run_lamer,
                 bg='#9b59b6', fg='white', font=('Segoe UI', 11, 'bold'), height=2, relief=tk.FLAT).pack(fill=tk.X, pady=10)
        
        right = ttk.Frame(parent)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.fig_lm = Figure(figsize=(7, 6), facecolor='#1a1a1a', dpi=100)
        self.canvas_lm = FigureCanvasTkAgg(self.fig_lm, right)
        self.canvas_lm.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def run_hot_injection(self):
        synth = HotInjectionSynthesis()
        result = synth.hot_injection_kinetics(
            self.conc_var.get(), self.inj_temp_var.get(),
            self.growth_temp_var.get(), self.growth_time_var.get()
        )
        
        self.fig_hi.clear()
        ax = self.fig_hi.add_subplot(121)
        ax.plot(np.array(result['timeline_s'])/60, result['temperature_C'], 'r-', lw=2)
        ax.set_xlabel('Время (мин)', color='white')
        ax.set_ylabel('Температура (°C)', color='white')
        ax.set_facecolor('#2d2d2d')
        ax.tick_params(colors='white')
        
        ax2 = self.fig_hi.add_subplot(122)
        ax2.plot(np.array(result['timeline_s'])/60, result['diameter_nm'], 'b-', lw=2)
        ax2.set_xlabel('Время (мин)', color='white')
        ax2.set_ylabel('Диаметр (нм)', color='white')
        ax2.set_facecolor('#2d2d2d')
        ax2.tick_params(colors='white')
        
        self.fig_hi.tight_layout()
        self.canvas_hi.draw()
    
    def run_lamer(self):
        result = LaMarKinetics.simulate_lamer_model(
            self.lamer_c0_var.get(), 1e-5, 1e-4, self.lamer_time_var.get()
        )
        
        self.fig_lm.clear()
        ax = self.fig_lm.add_subplot(131)
        ax.plot(result['time_min'], result['concentration_M'], 'g-', lw=2)
        ax.set_xlabel('Время (мин)', color='white')
        ax.set_ylabel('Концентрация (М)', color='white')
        ax.set_facecolor('#2d2d2d')
        ax.tick_params(colors='white')
        
        ax2 = self.fig_lm.add_subplot(132)
        ax2.plot(result['time_min'], result['particle_count'], 'b-', lw=2)
        ax2.set_facecolor('#2d2d2d')
        ax2.tick_params(colors='white')
        
        ax3 = self.fig_lm.add_subplot(133)
        ax3.plot(result['time_min'], result['diameter_nm'], 'purple', lw=2)
        ax3.set_facecolor('#2d2d2d')
        ax3.tick_params(colors='white')
        
        self.fig_lm.tight_layout()
        self.canvas_lm.draw()
