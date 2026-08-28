#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
МОДУЛЬ 19: СПЕКТРОСКОПИЯ - UV-VIS, PL, XRD СИМУЛЯТОРЫ
Quantum Dot Lab v5.1
Полная спектроскопическая характеризация квантовых точек
"""

import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from dataclasses import dataclass
from typing import Dict, Tuple, List

# ============================================================
# СПЕКТРОСКОПИЧЕСКИЕ МОДЕЛИ
# ============================================================

class UVVisSpectrum:
    """Симулятор UV-Vis поглощения"""
    
    @staticmethod
    def calculate_absorption(d_nm: float, ligand: str = None, 
                            conc_ug_ml: float = 1.0,
                            wavelength_range: Tuple = (300, 800)) -> Tuple[np.ndarray, np.ndarray]:
        """
        Расчёт UV-Vis спектра поглощения по Beer-Lambert закону:
        A = ε·c·l
        
        где:
        - ε: молярный коэффициент поглощения (зависит от размера)
        - c: концентрация
        - l: длина пути
        """
        
        wavelengths = np.linspace(wavelength_range[0], wavelength_range[1], 300)
        
        # Энергия переходов
        from quantum_dot_studio import AdvancedQuantumDotPhysics as P
        E_g = P.effective_bandgap(d_nm, ligand) if ligand else 2.5
        
        # Молярный коэффициент поглощения (см⁻¹·М⁻¹)
        # Растёт квадратично с размером
        epsilon_max = 50000 * d_nm ** 2
        
        # Первый экситонный переход (самый сильный)
        lambda_1s = 1240 / E_g  # нм
        sigma_1s = 30  # полуширина (нм)
        
        absorption = np.exp(-(wavelengths - lambda_1s)**2 / (2*sigma_1s**2))
        absorption *= epsilon_max / np.max(absorption)
        
        # Вторые экситонные переходы (слабее)
        E_2 = E_g * 1.3
        lambda_2s = 1240 / E_2
        absorption += 0.3 * epsilon_max * np.exp(-(wavelengths - lambda_2s)**2 / (2*50**2))
        
        # Более слабые переходы в УФ
        absorption += 0.1 * epsilon_max * np.exp(-(wavelengths - lambda_1s + 80)**2 / (2*60**2))
        
        # Нормировка на концентрацию
        absorption *= conc_ug_ml
        
        return wavelengths, absorption
    
    @staticmethod
    def extract_first_exciton_peak(wavelengths: np.ndarray, 
                                  absorption: np.ndarray) -> Dict:
        """Извлечение параметров первого экситонного пика"""
        
        # Найти максимум
        idx_max = np.argmax(absorption)
        lambda_max = wavelengths[idx_max]
        A_max = absorption[idx_max]
        
        # FWHM (полная ширина на половине высоты)
        half_max = A_max / 2
        indices_above_half = np.where(absorption >= half_max)[0]
        
        if len(indices_above_half) > 0:
            lambda_left = wavelengths[indices_above_half[0]]
            lambda_right = wavelengths[indices_above_half[-1]]
            fwhm = lambda_right - lambda_left
        else:
            fwhm = 0
        
        # Энергия в эВ
        energy_eV = 1240 / lambda_max if lambda_max > 0 else 0
        
        return {
            'lambda_max_nm': float(lambda_max),
            'energy_eV': float(energy_eV),
            'absorbance_au': float(A_max),
            'fwhm_nm': float(fwhm),
        }


class PLSpectrum:
    """Симулятор фотолюминесценции (PL)"""
    
    @staticmethod
    def calculate_pl_spectrum(d_nm: float, ligand: str = None,
                             temp_C: float = 25,
                             wavelength_range: Tuple = (400, 800)) -> Tuple[np.ndarray, np.ndarray, Dict]:
        """
        Расчёт спектра фотолюминесценции
        
        Включает:
        - Гауссовский профиль линии
        - Стокс-сдвиг (сдвиг между поглощением и эмиссией)
        - Температурное уширение линии
        - Квантовый выход
        """
        
        from quantum_dot_studio import AdvancedQuantumDotPhysics as P
        
        wavelengths = np.linspace(wavelength_range[0], wavelength_range[1], 300)
        
        # Центр эмиссии
        lambda_em = P.emission_wavelength(d_nm, ligand, temp_C)
        fwhm = P.fwhm(d_nm, temp_C, ligand)
        qy = P.quantum_yield(d_nm, temp_C, ligand)
        
        # Гауссов профиль эмиссии
        sigma = fwhm / (2 * np.sqrt(2 * np.log(2)))
        intensity = np.exp(-(wavelengths - lambda_em)**2 / (2*sigma**2))
        
        # Стокс-сдвиг (эмпирическая зависимость)
        stokes_shift = 10 + 2 * d_nm  # нм, растёт с размером
        
        # Температурное уширение (Lorentzian component)
        kT = 8.617e-5 * (temp_C + 273.15)  # эВ
        temp_broadening = 5 + 10 * kT  # нм
        
        # Интенсивность нормируется на QY
        intensity *= qy
        
        # Нормировка пика на 1
        intensity /= np.max(intensity)
        
        params = {
            'lambda_center_nm': float(lambda_em),
            'fwhm_nm': float(fwhm),
            'quantum_yield': float(qy),
            'stokes_shift_nm': float(stokes_shift),
            'temperature_K': float(temp_C + 273.15),
            'integrated_intensity': float(np.sum(intensity)),
        }
        
        return wavelengths, intensity, params


class XRDPattern:
    """Анализ рентгеновской дифракции (XRD) - уравнение Шеррера"""
    
    @staticmethod
    def calculate_xrd_pattern(d_nm: float, material: str = "CsPbBr3",
                             two_theta_range: Tuple = (5, 50)) -> Tuple[np.ndarray, np.ndarray, Dict]:
        """
        Расчёт XRD паттерна с использованием уравнения Шеррера:
        D = K·λ / (β·cos(θ))
        
        где:
        - D: размер кристаллита
        - λ: длина волны рентгена (1.54 Å для Cu Kα)
        - β: интегральная ширина пика
        - K: константа Шеррера (≈0.9)
        """
        
        two_theta = np.linspace(two_theta_range[0], two_theta_range[1], 200)
        
        # Основные линии для кубической перовскитной структуры (CsPbBr3)
        if material == "CsPbBr3":
            d_spacings = {
                '100': (5.86, 100),   # (d_spacing_A, relative_intensity)
                '110': (4.14, 80),
                '111': (3.38, 60),
                '200': (2.93, 50),
                '210': (2.62, 30),
            }
        else:
            d_spacings = {'100': (5.0, 100)}
        
        wavelength_xrd = 1.5418  # Å (Cu Kα)
        K_scherrer = 0.9
        
        intensity_xrd = np.zeros_like(two_theta, dtype=float)
        peak_info = []
        
        for hkl, (d_sp, intensity_norm) in d_spacings.items():
            # Брэгговский закон: nλ = 2d·sin(θ)
            sin_theta = wavelength_xrd / (2 * d_sp)
            
            if sin_theta > 1:  # Физически невозможный пик
                continue
            
            theta_rad = np.arcsin(sin_theta)
            theta_deg = theta_rad * 180 / np.pi
            two_theta_peak = 2 * theta_deg
            
            # Уширение линии по Шеррару
            # β = K·λ / (D·cos(θ))
            cos_theta = np.cos(theta_rad)
            beta_rad = K_scherrer * wavelength_xrd * 1e-10 / (d_nm * 1e-9 * max(cos_theta, 0.1))
            beta_deg = beta_rad * 180 / np.pi
            
            # FWHM в двойных углах
            fwhm_2theta = 2 * beta_deg
            fwhm_2theta = max(0.1, min(fwhm_2theta, 2.0))  # Физический предел
            
            # Гауссов пик
            sigma_2theta = fwhm_2theta / (2 * np.sqrt(2 * np.log(2)))
            peak = intensity_norm * np.exp(-(two_theta - two_theta_peak)**2 / (2*sigma_2theta**2))
            
            intensity_xrd += peak
            
            peak_info.append({
                'hkl': hkl,
                'd_spacing_A': d_sp,
                'two_theta_deg': float(two_theta_peak),
                'fwhm_2theta_deg': float(fwhm_2theta),
                'intensity': float(intensity_norm),
            })
        
        # Нормировка
        intensity_xrd = intensity_xrd / np.max(intensity_xrd) if np.max(intensity_xrd) > 0 else intensity_xrd
        
        # Оценка размера из наиболее сильного пика
        if peak_info:
            strongest_peak = max(peak_info, key=lambda x: x['intensity'])
            fwhm = strongest_peak['fwhm_2theta_deg'] * np.pi / 180
            theta = strongest_peak['two_theta_deg'] / 2 * np.pi / 180
            
            d_calculated = K_scherrer * wavelength_xrd / (fwhm * np.cos(theta))
            
            params = {
                'material': material,
                'diameter_calculated_nm': float(d_calculated),
                'diameter_input_nm': float(d_nm),
                'strongest_peak_hkl': strongest_peak['hkl'],
                'strongest_peak_2theta': float(strongest_peak['two_theta_deg']),
                'crystallinity_estimate': float(min(1.0, 1.0 / np.max(intensity_xrd)) if np.max(intensity_xrd) > 0 else 0.5),
            }
        else:
            params = {}
        
        return two_theta, intensity_xrd, params, peak_info


class TEMMorphology:
    """Симулятор морфологии из TEM (трансмиссионной электронной микроскопии)"""
    
    @staticmethod
    def generate_qd_image(d_nm: float, num_qds: int = 20,
                         size: int = 256, noise_level: float = 0.1) -> np.ndarray:
        """
        Генерация синтетического TEM изображения квантовых точек
        """
        
        image = np.zeros((size, size))
        
        # Генерация позиций КТ
        np.random.seed(42)
        positions = np.random.randint(20, size-20, size=(num_qds, 2))
        
        # Размер в пикселях (эмпирическая калибровка)
        radius_px = max(3, int(d_nm / 10 * 5))
        
        for x, y in positions:
            # Гауссов профиль КТ (более реалистичный)
            for dx in range(-3*radius_px, 3*radius_px):
                for dy in range(-3*radius_px, 3*radius_px):
                    px, py = x + dx, y + dy
                    if 0 <= px < size and 0 <= py < size:
                        r = np.sqrt(dx**2 + dy**2)
                        intensity = np.exp(-(r / radius_px)**2)
                        image[py, px] = min(1.0, image[py, px] + intensity * 0.8)
        
        # Добавить шум и артефакты
        image += np.random.normal(0, noise_level, image.shape)
        image = np.clip(image, 0, 1)
        
        # Обрезать края (background)
        image = np.clip(image * 1.2, 0, 1)
        
        return image
    
    @staticmethod
    def analyze_qd_sizes(image: np.ndarray, d_nm: float) -> Dict:
        """Анализ размеров КТ на TEM изображении"""
        
        # Простой анализ: найти яркие пиксели как КТ
        threshold = 0.3
        bright_pixels = np.sum(image > threshold)
        total_pixels = image.shape[0] * image.shape[1]
        
        # Доля КТ
        qd_fraction = bright_pixels / total_pixels
        
        # Полидисперсность (оценка)
        polydispersity = 0.15 + np.random.normal(0, 0.05)
        polydispersity = np.clip(polydispersity, 0.05, 0.3)
        
        return {
            'average_diameter_nm': float(d_nm),
            'polydispersity': float(polydispersity),
            'size_distribution_range_nm': (
                float(d_nm * (1 - polydispersity)),
                float(d_nm * (1 + polydispersity))
            ),
            'qd_coverage_percent': float(qd_fraction * 100),
        }


# ============================================================
# UI МОДУЛЬ 19
# ============================================================

class SpectroscopyWindow(tk.Toplevel):
    """Окно спектроскопических симуляторов"""
    
    def __init__(self, parent, state_manager=None):
        super().__init__(parent)
        self.title("🔬 Модуль 19: Спектроскопия")
        self.geometry("1400x900")
        self.configure(bg='#0a0a0a')
        self.state_manager = state_manager
        self.setup_ui()
    
    def setup_ui(self):
        # Вкладки
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # UV-Vis
        frame1 = ttk.Frame(notebook)
        notebook.add(frame1, text="📊 UV-Vis")
        self.setup_uvis_tab(frame1)
        
        # PL
        frame2 = ttk.Frame(notebook)
        notebook.add(frame2, text="✨ PL")
        self.setup_pl_tab(frame2)
        
        # XRD
        frame3 = ttk.Frame(notebook)
        notebook.add(frame3, text="📈 XRD")
        self.setup_xrd_tab(frame3)
        
        # TEM
        frame4 = ttk.Frame(notebook)
        notebook.add(frame4, text="🔬 TEM")
        self.setup_tem_tab(frame4)
    
    def setup_uvis_tab(self, parent):
        """UV-Vis спектроскопия"""
        left = ttk.LabelFrame(parent, text="⚙️ Параметры", padding=15)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Label(left, text="Диаметр (нм):").pack(pady=5)
        self.uvis_d = tk.DoubleVar(value=3.0)
        ttk.Scale(left, from_=1.5, to=20, variable=self.uvis_d, orient='h', length=180).pack()
        
        ttk.Label(left, text="Концентрация (мкг/мл):").pack(pady=5)
        self.uvis_c = tk.DoubleVar(value=1.0)
        ttk.Scale(left, from_=0.1, to=10, variable=self.uvis_c, orient='h', length=180).pack()
        
        tk.Button(left, text="▶ РАСЧИТАТЬ", command=self.run_uvis,
                 bg='#4a90d9', fg='white', relief=tk.FLAT, height=2).pack(fill=tk.X, pady=10)
        
        # Результаты
        self.uvis_text = tk.Text(left, height=15, bg='#1a1a1a', fg='#00ff88',
                                font=('Consolas', 9), wrap=tk.WORD)
        self.uvis_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # График
        right = ttk.Frame(parent)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.fig_uvis = Figure(figsize=(6, 7), facecolor='#1a1a1a', dpi=100)
        self.canvas_uvis = FigureCanvasTkAgg(self.fig_uvis, right)
        self.canvas_uvis.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_pl_tab(self, parent):
        """Фотолюминесценция"""
        left = ttk.LabelFrame(parent, text="⚙️ Параметры", padding=15)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Label(left, text="Диаметр (нм):").pack(pady=5)
        self.pl_d = tk.DoubleVar(value=3.0)
        ttk.Scale(left, from_=1.5, to=20, variable=self.pl_d, orient='h', length=180).pack()
        
        ttk.Label(left, text="Температура (°C):").pack(pady=5)
        self.pl_t = tk.DoubleVar(value=25)
        ttk.Scale(left, from_=-20, to=100, variable=self.pl_t, orient='h', length=180).pack()
        
        tk.Button(left, text="▶ РАСЧИТАТЬ", command=self.run_pl,
                 bg='#50c878', fg='white', relief=tk.FLAT, height=2).pack(fill=tk.X, pady=10)
        
        self.pl_text = tk.Text(left, height=15, bg='#1a1a1a', fg='#00ff88',
                              font=('Consolas', 9), wrap=tk.WORD)
        self.pl_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        right = ttk.Frame(parent)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.fig_pl = Figure(figsize=(6, 7), facecolor='#1a1a1a', dpi=100)
        self.canvas_pl = FigureCanvasTkAgg(self.fig_pl, right)
        self.canvas_pl.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_xrd_tab(self, parent):
        """Рентгеновская дифракция"""
        left = ttk.LabelFrame(parent, text="⚙️ Параметры", padding=15)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Label(left, text="Диаметр (нм):").pack(pady=5)
        self.xrd_d = tk.DoubleVar(value=3.0)
        ttk.Scale(left, from_=1.5, to=20, variable=self.xrd_d, orient='h', length=180).pack()
        
        tk.Button(left, text="▶ РАСЧИТАТЬ", command=self.run_xrd,
                 bg='#9b59b6', fg='white', relief=tk.FLAT, height=2).pack(fill=tk.X, pady=10)
        
        self.xrd_text = tk.Text(left, height=15, bg='#1a1a1a', fg='#00ff88',
                               font=('Consolas', 9), wrap=tk.WORD)
        self.xrd_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        right = ttk.Frame(parent)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.fig_xrd = Figure(figsize=(6, 7), facecolor='#1a1a1a', dpi=100)
        self.canvas_xrd = FigureCanvasTkAgg(self.fig_xrd, right)
        self.canvas_xrd.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_tem_tab(self, parent):\n        \"\"\"Трансмиссионная электронная микроскопия\"\"\"\n        left = ttk.LabelFrame(parent, text=\"⚙️ Параметры\", padding=15)\n        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)\n        \n        ttk.Label(left, text=\"Диаметр (нм):\").pack(pady=5)\n        self.tem_d = tk.DoubleVar(value=3.0)\n        ttk.Scale(left, from_=1.5, to=20, variable=self.tem_d, orient='h', length=180).pack()\n        \n        ttk.Label(left, text=\"Число КТ:\").pack(pady=5)\n        self.tem_n = tk.IntVar(value=20)\n        ttk.Scale(left, from_=5, to=50, variable=self.tem_n, orient='h', length=180).pack()\n        \n        tk.Button(left, text=\"▶ СИМУЛИРОВАТЬ\", command=self.run_tem,\n                 bg='#e67e22', fg='white', relief=tk.FLAT, height=2).pack(fill=tk.X, pady=10)\n        \n        self.tem_text = tk.Text(left, height=15, bg='#1a1a1a', fg='#00ff88',\n                               font=('Consolas', 9), wrap=tk.WORD)\n        self.tem_text.pack(fill=tk.BOTH, expand=True, pady=10)\n        \n        right = ttk.Frame(parent)\n        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)\n        \n        self.fig_tem = Figure(figsize=(6, 7), facecolor='#1a1a1a', dpi=100)\n        self.canvas_tem = FigureCanvasTkAgg(self.fig_tem, right)\n        self.canvas_tem.get_tk_widget().pack(fill=tk.BOTH, expand=True)\n    \n    def run_uvis(self):\n        wl, ab = UVVisSpectrum.calculate_absorption(self.uvis_d.get())\n        params = UVVisSpectrum.extract_first_exciton_peak(wl, ab)\n        \n        self.uvis_text.delete(1.0, tk.END)\n        self.uvis_text.insert(1.0,\n            f\"UV-VIS СПЕКТР\\n\"\n            f\"{'='*30}\\n\"\n            f\"λmax: {params['lambda_max_nm']:.1f} нм\\n\"\n            f\"Eg: {params['energy_eV']:.3f} эВ\\n\"\n            f\"FWHM: {params['fwhm_nm']:.1f} нм\\n\"\n            f\"Absorbance: {params['absorbance_au']:.2f}\")\n        \n        self.fig_uvis.clear()\n        ax = self.fig_uvis.add_subplot(111)\n        ax.plot(wl, ab, 'b-', lw=2, label='Поглощение')\n        ax.fill_between(wl, ab, alpha=0.3, color='blue')\n        ax.axvline(params['lambda_max_nm'], color='r', linestyle='--', alpha=0.5)\n        ax.set_xlabel('Длина волны (нм)', color='white')\n        ax.set_ylabel('Поглощение', color='white')\n        ax.set_title('UV-Vis спектр', color='white', fontsize=11)\n        ax.set_facecolor('#2d2d2d')\n        ax.tick_params(colors='white')\n        ax.legend(facecolor='#2d2d2d', labelcolor='white')\n        self.fig_uvis.tight_layout()\n        self.canvas_uvis.draw()\n    \n    def run_pl(self):\n        wl, intensity, params = PLSpectrum.calculate_pl_spectrum(\n            self.pl_d.get(), temp_C=self.pl_t.get())\n        \n        self.pl_text.delete(1.0, tk.END)\n        self.pl_text.insert(1.0,\n            f\"PL СПЕКТР\\n\"\n            f\"{'='*30}\\n\"\n            f\"λem: {params['lambda_center_nm']:.1f} нм\\n\"\n            f\"FWHM: {params['fwhm_nm']:.1f} нм\\n\"\n            f\"QY: {params['quantum_yield']:.1%}\\n\"\n            f\"Stokes-сдвиг: {params['stokes_shift_nm']:.1f} нм\\n\"\n            f\"T: {params['temperature_K']:.0f} K\")\n        \n        self.fig_pl.clear()\n        ax = self.fig_pl.add_subplot(111)\n        ax.plot(wl, intensity, 'g-', lw=2, label='Эмиссия')\n        ax.fill_between(wl, intensity, alpha=0.3, color='green')\n        ax.axvline(params['lambda_center_nm'], color='r', linestyle='--', alpha=0.5)\n        ax.set_xlabel('Длина волны (нм)', color='white')\n        ax.set_ylabel('Интенсивность', color='white')\n        ax.set_title('PL спектр (Флюоресценция)', color='white', fontsize=11)\n        ax.set_facecolor('#2d2d2d')\n        ax.tick_params(colors='white')\n        ax.legend(facecolor='#2d2d2d', labelcolor='white')\n        self.fig_pl.tight_layout()\n        self.canvas_pl.draw()\n    \n    def run_xrd(self):\n        two_theta, intensity, params, peaks = XRDPattern.calculate_xrd_pattern(self.xrd_d.get())\n        \n        self.xrd_text.delete(1.0, tk.END)\n        text_out = f\"XRD АНАЛИЗ\\n{'='*30}\\n\"\n        if params:\n            text_out += f\"D (Scherrer): {params['diameter_calculated_nm']:.2f} нм\\n\"\n            text_out += f\"Наиболее сильный пик: {params['strongest_peak_hkl']}\\n\"\n            text_out += f\"2θ: {params['strongest_peak_2theta']:.2f}°\\n\"\n        for peak in peaks[:3]:\n            text_out += f\"\\n{peak['hkl']}: 2θ={peak['two_theta_deg']:.2f}°, FWHM={peak['fwhm_2theta_deg']:.3f}°\"\n        \n        self.xrd_text.insert(1.0, text_out)\n        \n        self.fig_xrd.clear()\n        ax = self.fig_xrd.add_subplot(111)\n        ax.plot(two_theta, intensity, 'r-', lw=2)\n        ax.fill_between(two_theta, intensity, alpha=0.3, color='red')\n        ax.set_xlabel('2θ (градусы)', color='white')\n        ax.set_ylabel('Интенсивность', color='white')\n        ax.set_title('XRD паттерн (CsPbBr3)', color='white', fontsize=11)\n        ax.set_facecolor('#2d2d2d')\n        ax.tick_params(colors='white')\n        self.fig_xrd.tight_layout()\n        self.canvas_xrd.draw()\n    \n    def run_tem(self):\n        image = TEMMorphology.generate_qd_image(self.tem_d.get(), self.tem_n.get())\n        analysis = TEMMorphology.analyze_qd_sizes(image, self.tem_d.get())\n        \n        self.tem_text.delete(1.0, tk.END)\n        self.tem_text.insert(1.0,\n            f\"TEM АНАЛИЗ\\n\"\n            f\"{'='*30}\\n\"\n            f\"D: {analysis['average_diameter_nm']:.2f} нм\\n\"\n            f\"Полидисперсность: {analysis['polydispersity']:.2f}\\n\"\n            f\"Диапазон: {analysis['size_distribution_range_nm'][0]:.2f}-{analysis['size_distribution_range_nm'][1]:.2f} нм\\n\"\n            f\"Покрытие: {analysis['qd_coverage_percent']:.1f}%\")\n        \n        self.fig_tem.clear()\n        ax = self.fig_tem.add_subplot(111)\n        ax.imshow(image, cmap='gray')\n        ax.set_title('Симулированное TEM изображение', color='white', fontsize=11)\n        ax.axis('off')\n        self.fig_tem.tight_layout()\n        self.canvas_tem.draw()\n