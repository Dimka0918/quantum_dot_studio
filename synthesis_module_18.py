#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
МОДУЛЬ 18: СИНТЕЗ И КИНЕТИКА ГОРЯЧЕГО ВПРЫСКА
Quantum Dot Lab v5.1
Симуляция реального синтеза с кинетикой роста, контролем температуры и параметров
"""

import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime
import json
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple

# ============================================================
# КЛАССЫ СИНТЕЗА
# ============================================================

@dataclass
class Precursor:
    """Представление прекурсора"""
    name: str
    formula: str
    molar_mass: float  # г/моль
    decomposition_temp_C: float
    solubility_ug_ml: float
    comment: str = ""

class PrecursorDatabase:
    """База данных прекурсоров для перовскитов"""
    
    PRECURSORS = {
        'PbBr2': Precursor(
            name='Свинец(II) бромид',
            formula='PbBr2',
            molar_mass=367.0,
            decomposition_temp_C=550,
            solubility_ug_ml=500,
            comment='Источник свинца и брома'
        ),
        'PbI2': Precursor(
            name='Свинец(II) иодид',
            formula='PbI2',
            molar_mass=461.0,
            decomposition_temp_C=400,
            solubility_ug_ml=300,
            comment='Для красных КТ (NIR)'
        ),
        'Cs2CO3': Precursor(
            name='Карбонат цезия',
            formula='Cs2CO3',
            molar_mass=325.8,
            decomposition_temp_C=410,
            solubility_ug_ml=1000,
            comment='Источник цезия'
        ),
        'CsBr': Precursor(
            name='Бромид цезия',
            formula='CsBr',
            molar_mass=212.8,
            decomposition_temp_C=730,
            solubility_ug_ml=2000,
            comment='Источник цезия и брома'
        ),
        'CsI': Precursor(
            name='Иодид цезия',
            formula='CsI',
            molar_mass=259.8,
            decomposition_temp_C=636,
            solubility_ug_ml=3000,
            comment='Для NIR'
        ),
        'TBABr': Precursor(
            name='Бромид тетрабутиламмония',
            formula='C16H36NBr',
            molar_mass=322.4,
            decomposition_temp_C=200,
            solubility_ug_ml=5000,
            comment='Дополнительный источник брома'
        ),
        'OleicAcid': Precursor(
            name='Олеиновая кислота',
            formula='C18H34O2',
            molar_mass=282.5,
            decomposition_temp_C=360,
            solubility_ug_ml=10000,
            comment='Лиганд и компонент растворителя'
        ),
        'OleylAmine': Precursor(
            name='Олеиламин',
            formula='C18H37N',
            molar_mass=267.5,
            decomposition_temp_C=350,
            solubility_ug_ml=10000,
            comment='Лиганд и компонент растворителя'
        ),
    }
    
    @classmethod
    def get_precursor(cls, name: str) -> Precursor:
        return cls.PRECURSORS.get(name)
    
    @classmethod
    def get_all_names(cls) -> List[str]:
        return list(cls.PRECURSORS.keys())


class HotInjectionSynthesis:
    """Модель синтеза горячего впрыска (Hot Injection)"""
    
    def __init__(self):
        self.reaction_history = []
        self.temperature_profile = []
        self.size_evolution = []
    
    def calculate_precursor_decomposition(
        self,
        precursor_name: str,
        amount_mmol: float,
        temperature_C: float,
        time_s: float
    ) -> Dict:
        """
        Расчёт разложения прекурсора через Аррениусовский закон
        
        dN/dt = -k * N, где k = A * exp(-Ea/RT)
        """
        prec = PrecursorDatabase.get_precursor(precursor_name)
        if not prec:
            return {}
        
        # Параметры Аррениуса (типичные для перовскитных прекурсоров)
        A_ref = 1e6  # с^-1
        Ea = 100.0  # кДж/моль (энергия активации)
        R = 8.314  # Дж/моль/К
        
        T_K = temperature_C + 273.15
        
        # Константа скорости
        k = A_ref * np.exp(-Ea * 1000 / (R * T_K))
        
        # Концентрация оставшегося прекурсора: N(t) = N0 * exp(-k*t)
        remaining_mmol = amount_mmol * np.exp(-k * time_s)
        reacted_mmol = amount_mmol - remaining_mmol
        conversion = reacted_mmol / amount_mmol if amount_mmol > 0 else 0
        
        # Температура разложения влияет на скорость
        if temperature_C < prec.decomposition_temp_C - 50:
            warning = "⚠️ Недостаточная температура для эффективного разложения"
        elif temperature_C > prec.decomposition_temp_C + 100:
            warning = "🔥 Температура слишком высока, возможна деструкция"
        else:
            warning = "✅ Оптимальная температура разложения"
        
        return {
            'precursor': precursor_name,
            'initial_amount_mmol': amount_mmol,
            'reacted_mmol': float(reacted_mmol),
            'remaining_mmol': float(remaining_mmol),
            'conversion_percent': float(conversion * 100),
            'reaction_rate_constant_s': float(k),
            'warning': warning,
        }
    
    def hot_injection_kinetics(
        self,
        precursor_conc_M: float,
        injection_temp_C: float,
        growth_temp_C: float,
        growth_time_min: float,
        heating_rate_C_min: float = 10.0,
        solvent_volume_ml: float = 20.0
    ) -> Dict:
        """
        Основной расчёт кинетики горячего впрыска
        
        Этапы:
        1. Нагрев матрицы до T_inj
        2. Горячий впрыск прекурсоров
        3. Рост КТ при T_growth
        4. Охлаждение
        """
        
        # === ФАЗА 1: НАГРЕВ ===
        heating_time_s = (injection_temp_C - 20) / heating_rate_C_min * 60
        
        # === ФАЗА 2: ВПРЫСК И НАЧАЛЬНЫЙ РОСТ ===
        # При впрыске холодного раствора в горячую матрицу
        # происходит быстрое нагревание до T_inj
        T_inj_K = injection_temp_C + 273.15
        
        # Констант разложения при T_inj
        Ea_decomp = 80.0  # кДж/моль
        A_ref = 1e5  # с^-1
        k_inj = A_ref * np.exp(-Ea_decomp * 1000 / (8.314 * T_inj_K))
        
        # Время полного разложения прецурсора (90%)
        time_to_90_percent = -np.log(0.1) / k_inj
        
        # === ФАЗА 3: РОСТ ===
        T_growth_K = growth_temp_C + 273.15
        k_growth = A_ref * np.exp(-70.0 * 1000 / (8.314 * T_growth_K))
        
        growth_time_s = growth_time_min * 60
        
        # Модель роста: диаметр растёт со скоростью, зависящей от концентрации
        # d(t) = d0 + v_growth * t, где v_growth зависит от T и c
        
        d_initial = 1.5  # нм, начальные зародыши
        
        # Скорость роста (нм/мин) - эмпирическая зависимость
        growth_rate = 0.02 * (growth_temp_C - 100) * np.sqrt(precursor_conc_M)
        growth_rate = np.clip(growth_rate, 0.01, 0.5)  # предел 0.01-0.5 нм/мин
        
        d_final = d_initial + growth_rate * growth_time_min
        d_final = np.clip(d_final, 1.5, 20.0)
        
        # Кристалличность растёт с временем роста
        crystallinity = min(0.98, 0.5 + 0.48 * (1 - np.exp(-growth_time_min / 5)))
        
        # Выход синтеза
        # Факторы: разложение прецурсора, кристалличность, потери при фильтрации
        yield_factor = (0.9 * min(1, time_to_90_percent / 60) + 
                       0.05 * crystallinity + 
                       0.05 * (1 - np.exp(-growth_time_min/10)))
        yield_factor = min(0.95, yield_factor)
        
        # Время инкубации (lag phase перед нуклеацией)
        supersaturation = 1.2  # 20% пересыщение
        lag_time_s = max(1, (10 / k_growth) * np.log(1 / (1 - (supersaturation - 1))))
        
        # === ТЕМПЕРАТУРНЫЙ ПРОФИЛЬ ===
        t_profile = []
        T_profile = []
        d_profile = []
        
        # Нагрев (0 - heating_time)
        t_heat = np.linspace(0, heating_time_s, 50)
        for t in t_heat:
            t_profile.append(t)
            T_profile.append(20 + (injection_temp_C - 20) * t / heating_time_s)
            d_profile.append(0)
        
        # Впрыск + инкубация (heating_time - heating_time + lag_time)
        t_injection = np.linspace(0, lag_time_s, 30)
        for t in t_injection:
            t_profile.append(heating_time_s + t)
            T_profile.append(injection_temp_C)
            d_profile.append(0)
        
        # Рост (heating_time + lag_time - heating_time + lag_time + growth_time)
        t_growth = np.linspace(0, growth_time_s, 100)
        for t in t_growth:
            t_profile.append(heating_time_s + lag_time_s + t)
            T_profile.append(growth_temp_C)
            d_profile.append(d_initial + growth_rate * (t / 60))
        
        # Охлаждение (за 10 минут)
        cooling_time_s = 600
        t_cooling = np.linspace(0, cooling_time_s, 50)
        for t in t_cooling:
            t_profile.append(heating_time_s + lag_time_s + growth_time_s + t)
            T = growth_temp_C - (growth_temp_C - 50) * t / cooling_time_s
            T_profile.append(T)
            d_profile.append(d_final)
        
        # === ВЫХОД ИНФОРМАЦИИ ===
        return {
            'timeline_s': [float(t) for t in t_profile],
            'temperature_C': [float(T) for T in T_profile],
            'diameter_nm': [float(d) for d in d_profile],
            
            'final_diameter_nm': float(d_final),
            'growth_rate_nm_min': float(growth_rate),
            'growth_time_min': float(growth_time_min),
            
            'crystallinity': float(crystallinity),
            'yield_percent': float(yield_factor * 100),
            
            'heating_time_s': float(heating_time_s),
            'lag_time_s': float(lag_time_s),
            'total_time_min': float((heating_time_s + lag_time_s + growth_time_s) / 60),
            
            'decomposition_efficiency': float(min(1, time_to_90_percent / 60)),
            'conversion_percent': float(min(95, 90 * (1 - np.exp(-growth_time_min / 10)))),
            
            'injection_temp_C': float(injection_temp_C),
            'growth_temp_C': float(growth_temp_C),
            'precursor_conc_M': float(precursor_conc_M),
        }


class LaMarKinetics:
    """Классическая модель Ла Мера для роста наночастиц"""
    
    @staticmethod
    def simulate_lamer_model(
        c0_M: float,
        k_nuc: float,
        k_growth: float,
        t_max_min: float,
        temp_C: float = 200
    ) -> Dict:
        """
        Три фазы роста:
        1. Инкубация (нет нуклеации)
        2. Быстрая нуклеация
        3. Коалесцентный рост (Ostwald ripening)
        
        Уравнения:
        dc/dt = -k_growth * N * c - k_nuc * c
        dN/dt = k_nuc * c - k_growth_nuc * N
        """
        
        # Температурная зависимость
        T_K = temp_C + 273.15
        k_nuc_T = k_nuc * np.exp(-25000 / 8.314 / T_K)
        k_growth_T = k_growth * np.exp(-15000 / 8.314 / T_K)
        
        # Параметры Ла Мера
        c_crit = 1.1 * c0_M  # критическое пересыщение
        
        # Время достижения критической концентрации
        if c0_M > 0:
            t_induction = -np.log(1 - (c_crit - c0_M) / c0_M) / (k_nuc_T * c0_M)
            t_induction = max(0.01, min(5, t_induction))
        else:
            t_induction = 1
        
        # === МОДЕЛИРОВАНИЕ ===
        dt = 0.01  # шаг по времени (мин)
        n_steps = int(t_max_min / dt)
        
        t = np.linspace(0, t_max_min, n_steps)
        c = np.zeros(n_steps)
        N = np.zeros(n_steps)
        d = np.zeros(n_steps)
        
        c[0] = c0_M
        N[0] = 0
        d[0] = 0
        
        for i in range(1, n_steps):
            ti = t[i]
            ci = c[i-1]
            Ni = N[i-1]
            
            if ti < t_induction:
                # Инкубационный период
                c[i] = c0_M
                N[i] = 0
                d[i] = 0
            else:
                # Фаза нуклеации + рост
                # Упрощённый подход: максимум нуклеации в начале фазы роста
                tau = (ti - t_induction) / (t_max_min - t_induction)
                
                # Число частиц (гауссово распределение нуклеации)
                N[i] = k_nuc_T * c0_M * (t_max_min - t_induction) * np.exp(-(tau - 0.2)**2 / 0.1)
                
                # Потребление прецурсора
                dc_dt = -k_growth_T * N[i] * ci if N[i] > 0 else 0
                c[i] = max(0, ci + dc_dt * dt)
                
                # Средний диаметр растёт
                if N[i] > 0:
                    # Монодисперсная модель: все частицы растут одинаково
                    d_growth = (c0_M - c[i]) / N[i] * 0.5  # нм
                    d[i] = 1.5 + min(d_growth, 15)  # ограничение размера
                else:
                    d[i] = 0
        
        # === АНАЛИЗ РЕЗУЛЬТАТОВ ===
        idx_max_N = np.argmax(N)
        idx_nucleation_end = np.where(N > 0.9 * np.max(N))[0]
        if len(idx_nucleation_end) > 0:
            t_nucleation_end = t[idx_nucleation_end[-1]]
        else:
            t_nucleation_end = t_induction
        
        return {
            'time_min': t.tolist(),
            'concentration_M': c.tolist(),
            'particle_count': N.tolist(),
            'diameter_nm': d.tolist(),
            
            'induction_time_min': float(t_induction),
            'nucleation_time_min': float(t_nucleation_end - t_induction),
            'growth_time_min': float(t_max_min - t_nucleation_end),
            
            'max_particles': float(np.max(N)),
            'final_diameter_nm': float(d[-1]),
            'final_concentration_M': float(c[-1]),
            
            'polydispersity': 0.15,  # типичное значение
        }


# ============================================================
# UI МОДУЛЬ
# ============================================================

class SynthesisWindow(tk.Toplevel):
    """Окно для симуляции синтеза"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🧪 Модуль 18: Синтез и кинетика")
        self.geometry("1200x900")
        self.configure(bg='#0a0a0a')
        
        self.setup_ui()
    
    def setup_ui(self):
        # ===== ВКЛАДКИ =====
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладка 1: Горячий впрыск
        self.hot_injection_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.hot_injection_frame, text="🔥 Горячий впрыск")
        self.setup_hot_injection_tab()
        
        # Вкладка 2: Ла Мер
        self.lamer_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.lamer_frame, text="📈 Ла Мер")
        self.setup_lamer_tab()
    
    def setup_hot_injection_tab(self):
        """Настройка вкладки горячего впрыска"""
        
        # === ЛЕВАЯ ПАНЕЛЬ: ПАРАМЕТРЫ ===
        left_frame = ttk.LabelFrame(self.hot_injection_frame, text="⚙️ Параметры синтеза", padding=15)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # Прецурсор
        ttk.Label(left_frame, text="Основной прецурсор:").grid(row=0, column=0, sticky='w', pady=5)
        self.precursor_var = tk.StringVar(value="PbBr2")
        precursor_combo = ttk.Combobox(left_frame, textvariable=self.precursor_var, 
                                       values=PrecursorDatabase.get_all_names(), state='readonly', width=15)
        precursor_combo.grid(row=0, column=1, padx=5, pady=5)
        
        # Концентрация
        ttk.Label(left_frame, text="Концентрация (М):").grid(row=1, column=0, sticky='w', pady=5)
        self.conc_var = tk.DoubleVar(value=0.2)
        ttk.Scale(left_frame, from_=0.05, to=1.0, variable=self.conc_var, 
                 orient='horizontal', length=200).grid(row=1, column=1, padx=5, pady=5)
        self.conc_label = ttk.Label(left_frame, text="0.20 М")
        self.conc_label.grid(row=1, column=2, padx=5)
        self.conc_var.trace('w', lambda *a: self.conc_label.config(text=f"{self.conc_var.get():.2f} М"))
        
        # Температура инъекции
        ttk.Label(left_frame, text="Т инъекции (°C):").grid(row=2, column=0, sticky='w', pady=5)
        self.inj_temp_var = tk.DoubleVar(value=180)
        ttk.Scale(left_frame, from_=100, to=250, variable=self.inj_temp_var,
                 orient='horizontal', length=200).grid(row=2, column=1, padx=5, pady=5)
        self.inj_temp_label = ttk.Label(left_frame, text="180 °C")
        self.inj_temp_label.grid(row=2, column=2, padx=5)
        self.inj_temp_var.trace('w', lambda *a: self.inj_temp_label.config(text=f"{self.inj_temp_var.get():.0f} °C"))
        
        # Температура роста
        ttk.Label(left_frame, text="Т роста (°C):").grid(row=3, column=0, sticky='w', pady=5)
        self.growth_temp_var = tk.DoubleVar(value=210)
        ttk.Scale(left_frame, from_=100, to=280, variable=self.growth_temp_var,
                 orient='horizontal', length=200).grid(row=3, column=1, padx=5, pady=5)
        self.growth_temp_label = ttk.Label(left_frame, text="210 °C")
        self.growth_temp_label.grid(row=3, column=2, padx=5)
        self.growth_temp_var.trace('w', lambda *a: self.growth_temp_label.config(text=f"{self.growth_temp_var.get():.0f} °C"))
        
        # Время роста
        ttk.Label(left_frame, text="Время роста (мин):").grid(row=4, column=0, sticky='w', pady=5)
        self.growth_time_var = tk.DoubleVar(value=5)
        ttk.Scale(left_frame, from_=1, to=60, variable=self.growth_time_var,
                 orient='horizontal', length=200).grid(row=4, column=1, padx=5, pady=5)
        self.growth_time_label = ttk.Label(left_frame, text="5 мин")
        self.growth_time_label.grid(row=4, column=2, padx=5)
        self.growth_time_var.trace('w', lambda *a: self.growth_time_label.config(text=f"{self.growth_time_var.get():.1f} мин"))
        
        # Скорость нагрева
        ttk.Label(left_frame, text="Скорость нагрева (°C/мин):").grid(row=5, column=0, sticky='w', pady=5)
        self.heating_rate_var = tk.DoubleVar(value=10.0)
        ttk.Scale(left_frame, from_=1, to=30, variable=self.heating_rate_var,
                 orient='horizontal', length=200).grid(row=5, column=1, padx=5, pady=5)
        self.heating_rate_label = ttk.Label(left_frame, text="10 °C/мин")
        self.heating_rate_label.grid(row=5, column=2, padx=5)
        self.heating_rate_var.trace('w', lambda *a: self.heating_rate_label.config(text=f"{self.heating_rate_var.get():.1f} °C/мин"))
        
        # Кнопки
        ttk.Separator(left_frame, orient='horizontal').grid(row=6, column=0, columnspan=3, sticky='ew', pady=10)
        
        tk.Button(left_frame, text="▶ СИМУЛИРОВАТЬ", command=self.run_hot_injection,
                 bg='#ff6b35', fg='white', font=('Segoe UI', 11, 'bold'),
                 height=2, relief=tk.FLAT).grid(row=7, column=0, columnspan=3, sticky='ew', pady=5)
        
        tk.Button(left_frame, text="💾 Сохранить рецепт", command=self.save_recipe,
                 bg='#3c3c3c', fg='white', relief=tk.FLAT).grid(row=8, column=0, columnspan=3, sticky='ew', pady=5)
        
        # === ПРАВАЯ ПАНЕЛЬ: ГРАФИКИ ===
        right_frame = ttk.Frame(self.hot_injection_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.synthesis_figure = Figure(figsize=(8, 7), facecolor='#1a1a1a', dpi=100)
        self.synthesis_canvas = FigureCanvasTkAgg(self.synthesis_figure, right_frame)
        self.synthesis_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # === РЕЗУЛЬТАТЫ ===
        results_frame = ttk.LabelFrame(right_frame, text="📊 Результаты", padding=10)
        results_frame.pack(fill=tk.X, pady=10)
        
        self.results_text = tk.Text(results_frame, height=10, bg='#1a1a1a', fg='#00ff88',
                                   font=('Consolas', 9), wrap=tk.WORD)
        self.results_text.pack(fill=tk.BOTH, expand=True)
    
    def setup_lamer_tab(self):
        """Настройка вкладки Ла Мера"""
        
        left_frame = ttk.LabelFrame(self.lamer_frame, text="⚙️ Параметры Ла Мера", padding=15)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Label(left_frame, text="Начальная конц. (М):").grid(row=0, column=0, sticky='w', pady=5)
        self.lamer_c0_var = tk.DoubleVar(value=0.3)
        ttk.Scale(left_frame, from_=0.1, to=1.0, variable=self.lamer_c0_var,
                 orient='horizontal', length=200).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(left_frame, text="K нуклеации:").grid(row=1, column=0, sticky='w', pady=5)
        self.lamer_k_nuc_var = tk.DoubleVar(value=1e-5)
        ttk.Scale(left_frame, from_=1e-7, to=1e-3, variable=self.lamer_k_nuc_var,
                 orient='horizontal', length=200).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(left_frame, text="K роста:").grid(row=2, column=0, sticky='w', pady=5)
        self.lamer_k_growth_var = tk.DoubleVar(value=1e-4)
        ttk.Scale(left_frame, from_=1e-6, to=1e-2, variable=self.lamer_k_growth_var,
                 orient='horizontal', length=200).grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(left_frame, text="Время (мин):").grid(row=3, column=0, sticky='w', pady=5)
        self.lamer_time_var = tk.DoubleVar(value=30)
        ttk.Scale(left_frame, from_=1, to=120, variable=self.lamer_time_var,
                 orient='horizontal', length=200).grid(row=3, column=1, padx=5, pady=5)
        
        ttk.Label(left_frame, text="Температура (°C):").grid(row=4, column=0, sticky='w', pady=5)
        self.lamer_temp_var = tk.DoubleVar(value=200)
        ttk.Scale(left_frame, from_=100, to=280, variable=self.lamer_temp_var,
                 orient='horizontal', length=200).grid(row=4, column=1, padx=5, pady=5)
        
        tk.Button(left_frame, text="▶ СИМУЛИРОВАТЬ", command=self.run_lamer,
                 bg='#9b59b6', fg='white', font=('Segoe UI', 11, 'bold'),
                 height=2, relief=tk.FLAT).grid(row=5, column=0, columnspan=2, sticky='ew', pady=10)
        
        right_frame = ttk.Frame(self.lamer_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.lamer_figure = Figure(figsize=(8, 7), facecolor='#1a1a1a', dpi=100)
        self.lamer_canvas = FigureCanvasTkAgg(self.lamer_figure, right_frame)
        self.lamer_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def run_hot_injection(self):
        """Запуск симуляции горячего впрыска"""
        
        synth = HotInjectionSynthesis()
        result = synth.hot_injection_kinetics(
            precursor_conc_M=self.conc_var.get(),
            injection_temp_C=self.inj_temp_var.get(),
            growth_temp_C=self.growth_temp_var.get(),
            growth_time_min=self.growth_time_var.get(),
            heating_rate_C_min=self.heating_rate_var.get(),
        )
        
        # === ОТОБРАЖЕНИЕ РЕЗУЛЬТАТОВ ===
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0,
            f"РЕЗУЛЬТАТЫ СИНТЕЗА ГОРЯЧЕГО ВПРЫСКА\n"
            f"{'='*50}\n\n"
            f"📏 РАЗМЕР И МОРФОЛОГИЯ\n"
            f"  Конечный диаметр: {result['final_diameter_nm']:.2f} нм\n"
            f"  Скорость роста: {result['growth_rate_nm_min']:.3f} нм/мин\n"
            f"  Кристалличность: {result['crystallinity']:.1%}\n\n"
            f"⏱️ ВРЕМЕННЫЕ ПАРАМЕТРЫ\n"
            f"  Нагрев: {result['heating_time_s']/60:.1f} мин\n"
            f"  Инкубация: {result['lag_time_s']/60:.2f} мин\n"
            f"  Рост: {result['growth_time_min']:.1f} мин\n"
            f"  Всего: {result['total_time_min']:.1f} мин\n\n"
            f"⚗️ ВЫХОД И ЭФФЕКТИВНОСТЬ\n"
            f"  Выход синтеза: {result['yield_percent']:.1f} %\n"
            f"  Конверсия: {result['conversion_percent']:.1f} %\n"
            f"  Разложение: {result['decomposition_efficiency']:.1%}\n"
        )
        
        # === ГРАФИКИ ===
        self.synthesis_figure.clear()
        
        ax1 = self.synthesis_figure.add_subplot(2, 2, 1)
        ax1.plot(np.array(result['timeline_s'])/60, result['temperature_C'], 'r-', lw=2)
        ax1.fill_between(np.array(result['timeline_s'])/60, result['temperature_C'], alpha=0.3, color='red')
        ax1.set_xlabel('Время (мин)', color='white')
        ax1.set_ylabel('Температура (°C)', color='white')
        ax1.set_title('Температурный профиль', color='white', fontsize=10)
        ax1.set_facecolor('#2d2d2d')
        ax1.tick_params(colors='white')
        
        ax2 = self.synthesis_figure.add_subplot(2, 2, 2)
        ax2.plot(np.array(result['timeline_s'])/60, result['diameter_nm'], 'b-', lw=2)
        ax2.set_xlabel('Время (мин)', color='white')
        ax2.set_ylabel('Диаметр (нм)', color='white')
        ax2.set_title('Эволюция размера КТ', color='white', fontsize=10)
        ax2.set_facecolor('#2d2d2d')
        ax2.tick_params(colors='white')
        ax2.grid(True, alpha=0.2, color='white')
        
        ax3 = self.synthesis_figure.add_subplot(2, 2, 3)
        phases = ['Нагрев', 'Инкубация', 'Рост', 'Охлаждение']
        times = [result['heating_time_s']/60, result['lag_time_s']/60, 
                result['growth_time_min'], 10]
        colors = ['#ff6b35', '#f39c12', '#2ecc71', '#3498db']
        ax3.barh(phases, times, color=colors)
        ax3.set_xlabel('Время (мин)', color='white')
        ax3.set_title('Временные фазы синтеза', color='white', fontsize=10)
        ax3.set_facecolor('#2d2d2d')
        ax3.tick_params(colors='white')
        
        ax4 = self.synthesis_figure.add_subplot(2, 2, 4)
        metrics = ['Выход', 'Кристалличность', 'Конверсия']
        values = [result['yield_percent']/100, result['crystallinity'], result['conversion_percent']/100]
        ax4.bar(metrics, values, color=['#e74c3c', '#2ecc71', '#3498db'])
        ax4.set_ylim(0, 1)
        ax4.set_ylabel('Доля', color='white')
        ax4.set_title('Показатели эффективности', color='white', fontsize=10)
        ax4.set_facecolor('#2d2d2d')
        ax4.tick_params(colors='white')
        for i, v in enumerate(values):
            ax4.text(i, v + 0.02, f'{v:.1%}', ha='center', color='white', fontsize=9)
        
        self.synthesis_figure.tight_layout()
        self.synthesis_canvas.draw()
    
    def run_lamer(self):
        """Запуск симуляции Ла Мера"""
        
        lamer = LaMarKinetics()
        result = lamer.simulate_lamer_model(
            c0_M=self.lamer_c0_var.get(),
            k_nuc=self.lamer_k_nuc_var.get(),
            k_growth=self.lamer_k_growth_var.get(),
            t_max_min=self.lamer_time_var.get(),
            temp_C=self.lamer_temp_var.get(),
        )
        
        # === ГРАФИКИ ===
        self.lamer_figure.clear()
        
        t = result['time_min']
        
        ax1 = self.lamer_figure.add_subplot(2, 2, 1)
        ax1.plot(t, result['concentration_M'], 'g-', lw=2)
        ax1.axvline(result['induction_time_min'], color='r', linestyle='--', alpha=0.5, label='Инкубация')
        ax1.set_xlabel('Время (мин)', color='white')
        ax1.set_ylabel('Концентрация (М)', color='white')
        ax1.set_title('Потребление прецурсора', color='white', fontsize=10)
        ax1.set_facecolor('#2d2d2d')
        ax1.tick_params(colors='white')
        ax1.legend(loc='best', facecolor='#2d2d2d', labelcolor='white')
        
        ax2 = self.lamer_figure.add_subplot(2, 2, 2)
        ax2.plot(t, result['particle_count'], 'b-', lw=2)
        ax2.set_xlabel('Время (мин)', color='white')
        ax2.set_ylabel('Число частиц', color='white')
        ax2.set_title('Кинетика нуклеации', color='white', fontsize=10)
        ax2.set_facecolor('#2d2d2d')
        ax2.tick_params(colors='white')
        
        ax3 = self.lamer_figure.add_subplot(2, 2, 3)
        ax3.plot(t, result['diameter_nm'], 'purple', lw=2)
        ax3.set_xlabel('Время (мин)', color='white')
        ax3.set_ylabel('Средний диаметр (нм)', color='white')
        ax3.set_title('Рост размера частиц', color='white', fontsize=10)
        ax3.set_facecolor('#2d2d2d')
        ax3.tick_params(colors='white')
        ax3.grid(True, alpha=0.2, color='white')
        
        ax4 = self.lamer_figure.add_subplot(2, 2, 4)
        ax4.text(0.1, 0.9, f"РЕЗУЛЬТАТЫ ЛА МЕРА", fontsize=12, color='white', 
                weight='bold', transform=ax4.transAxes)
        ax4.text(0.1, 0.75, f"Конечный диаметр: {result['final_diameter_nm']:.2f} нм", 
                fontsize=10, color='#2ecc71', transform=ax4.transAxes, family='monospace')
        ax4.text(0.1, 0.65, f"Макс. частиц: {result['max_particles']:.0f}", 
                fontsize=10, color='#3498db', transform=ax4.transAxes, family='monospace')
        ax4.text(0.1, 0.55, f"Инкубация: {result['induction_time_min']:.2f} мин", 
                fontsize=10, color='#f39c12', transform=ax4.transAxes, family='monospace')
        ax4.text(0.1, 0.45, f"Нуклеация: {result['nucleation_time_min']:.2f} мин", 
                fontsize=10, color='#e74c3c', transform=ax4.transAxes, family='monospace')
        ax4.text(0.1, 0.35, f"Рост: {result['growth_time_min']:.2f} мин", 
                fontsize=10, color='#9b59b6', transform=ax4.transAxes, family='monospace')
        ax4.text(0.1, 0.25, f"Полидисперсность: {result['polydispersity']:.2f}", 
                fontsize=10, color='#00aaff', transform=ax4.transAxes, family='monospace')
        ax4.axis('off')
        ax4.set_facecolor('#1a1a1a')
        
        self.lamer_figure.tight_layout()
        self.lamer_canvas.draw()
    
    def save_recipe(self):
        """Сохранение текущих параметров как рецепта"""
        
        dialog = tk.Toplevel(self)
        dialog.title("💾 Сохранить рецепт")
        dialog.geometry("400x200")
        dialog.configure(bg='#0a0a0a')
        
        ttk.Label(dialog, text="Название рецепта:").pack(pady=10, padx=20)
        name_var = tk.StringVar(value=f"Custom_QD_{datetime.now().strftime('%Y%m%d_%H%M')}")
        ttk.Entry(dialog, textvariable=name_var, width=40).pack(pady=5, padx=20)
        
        ttk.Label(dialog, text="Описание:").pack(pady=10, padx=20)
        desc_text = tk.Text(dialog, height=4, width=40, bg='#1a1a1a', fg='#00ff88',
                            font=('Consolas', 9))
        desc_text.pack(pady=5, padx=20)
        
        def save():
            recipe = {
                'name': name_var.get(),
                'description': desc_text.get(1.0, tk.END).strip(),
                'precursor': self.precursor_var.get(),
                'concentration_M': self.conc_var.get(),
                'injection_temp_C': self.inj_temp_var.get(),
                'growth_temp_C': self.growth_temp_var.get(),
                'growth_time_min': self.growth_time_var.get(),
                'heating_rate_C_min': self.heating_rate_var.get(),
                'created_at': datetime.now().isoformat(),
            }
            
            with open(f"recipe_{name_var.get()}.json", 'w', encoding='utf-8') as f:
                json.dump(recipe, f, indent=2, ensure_ascii=False)
            
            messagebox.showinfo("Успех", f"Рецепт сохранён: {name_var.get()}")
            dialog.destroy()
        
        tk.Button(dialog, text="💾 СОХРАНИТЬ", command=save, bg='#2ecc71', fg='white',
                 relief=tk.FLAT).pack(pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Quantum Dot Lab - Модуль 18")
    root.geometry("100x100")
    
    win = SynthesisWindow(root)
    root.mainloop()
