#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
МОДУЛЬ 19: СПЕКТРОСКОПИЯ - UV-VIS, PL, XRD СИМУЛЯТОРЫ
Quantum Dot Lab v5.1
Полная спектроскопическая характеризация квантовых точек
"""

import numpy as np
import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from typing import Tuple, Dict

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
        """
        wavelengths = np.linspace(wavelength_range[0], wavelength_range[1], 300)
        E_g = 2.35 + 3.5/(d_nm**2)  # Приблизительная формула Brus
        epsilon_max = 50000 * d_nm ** 2
        
        # Первый экситонный переход
        lambda_1s = 1240 / E_g
        sigma_1s = 30
        absorption = np.exp(-(wavelengths - lambda_1s)**2 / (2*sigma_1s**2))
        absorption *= epsilon_max / np.max(absorption) if np.max(absorption) > 0 else 0
        
        # Вторые экситонные переходы
        E_2 = E_g * 1.3
        lambda_2s = 1240 / E_2
        absorption += 0.3 * epsilon_max * np.exp(-(wavelengths - lambda_2s)**2 / (2*50**2))
        
        absorption *= conc_ug_ml
        return wavelengths, absorption

class PLSpectrum:
    """Симулятор фотолюминесценции"""
    
    @staticmethod
    def calculate_pl_spectrum(d_nm: float, ligand: str = None,
                             temp_C: float = 25,
                             wavelength_range: Tuple = (400, 800)) -> Tuple[np.ndarray, np.ndarray, Dict]:
        wavelengths = np.linspace(wavelength_range[0], wavelength_range[1], 300)
        
        # Энергия щели и длина волны
        E_g = 2.35 + 3.5/(d_nm**2)
        lambda_em = 1240 / E_g
        fwhm = 20 + 5 * np.exp(-d_nm/5)
        qy = 0.5 * (1 - np.exp(-d_nm/2))
        
        sigma = fwhm / (2 * np.sqrt(2 * np.log(2)))
        intensity = np.exp(-(wavelengths - lambda_em)**2 / (2*sigma**2))
        
        stokes_shift = 10 + 2 * d_nm
        intensity *= qy
        intensity /= np.max(intensity) if np.max(intensity) > 0 else 1
        
        params = {
            'lambda_center_nm': float(lambda_em),
            'fwhm_nm': float(fwhm),
            'quantum_yield': float(qy),
            'stokes_shift_nm': float(stokes_shift),
            'temperature_K': float(temp_C + 273.15),
        }
        return wavelengths, intensity, params

class XRDPattern:
    """Анализ рентгеновской дифракции - Scherrer equation"""
    
    @staticmethod
    def calculate_xrd_pattern(d_nm: float, material: str = "CsPbBr3",
                             two_theta_range: Tuple = (5, 50)) -> Tuple[np.ndarray, np.ndarray, Dict, list]:
        two_theta = np.linspace(two_theta_range[0], two_theta_range[1], 200)
        
        d_spacings = {
            '100': (5.86, 100),
            '110': (4.14, 80),
            '111': (3.38, 60),
            '200': (2.93, 50),
        }
        
        wavelength_xrd = 1.5418
        K_scherrer = 0.9
        intensity_xrd = np.zeros_like(two_theta, dtype=float)
        peak_info = []
        
        for hkl, (d_sp, intensity_norm) in d_spacings.items():
            sin_theta = wavelength_xrd / (2 * d_sp)
            if sin_theta > 1:
                continue
            
            theta_rad = np.arcsin(sin_theta)
            theta_deg = theta_rad * 180 / np.pi
            two_theta_peak = 2 * theta_deg
            
            cos_theta = np.cos(theta_rad)
            beta_rad = K_scherrer * wavelength_xrd * 1e-10 / (d_nm * 1e-9 * max(cos_theta, 0.1))
            beta_deg = beta_rad * 180 / np.pi
            fwhm_2theta = 2 * beta_deg
            fwhm_2theta = max(0.1, min(fwhm_2theta, 2.0))
            
            sigma_2theta = fwhm_2theta / (2 * np.sqrt(2 * np.log(2)))
            peak = intensity_norm * np.exp(-(two_theta - two_theta_peak)**2 / (2*sigma_2theta**2))
            intensity_xrd += peak
            
            peak_info.append({
                'hkl': hkl,
                'd_spacing_A': d_sp,
                'two_theta_deg': float(two_theta_peak),
                'fwhm_2theta_deg': float(fwhm_2theta),
            })
        
        intensity_xrd = intensity_xrd / np.max(intensity_xrd) if np.max(intensity_xrd) > 0 else intensity_xrd
        
        params = {'diameter_nm': float(d_nm)}
        return two_theta, intensity_xrd, params, peak_info

# ============================================================
# UI МОДУЛЬ 19
# ============================================================

class SpectroscopyWindow(tk.Toplevel):
    """Окно спектроскопических симуляторов"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🔬 Модуль 19: Спектроскопия")
        self.geometry("1400x900")
        self.configure(bg='#0a0a0a')
        self.setup_ui()
    
    def setup_ui(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        frame1 = ttk.Frame(notebook)
        notebook.add(frame1, text="📊 UV-Vis")
        self.setup_uvis_tab(frame1)
        
        frame2 = ttk.Frame(notebook)
        notebook.add(frame2, text="✨ PL")
        self.setup_pl_tab(frame2)
        
        frame3 = ttk.Frame(notebook)
        notebook.add(frame3, text="📈 XRD")
        self.setup_xrd_tab(frame3)
    
    def setup_uvis_tab(self, parent):
        left = ttk.LabelFrame(parent, text="⚙️ Параметры", padding=15)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        ttk.Label(left, text="Диаметр (нм):").pack(pady=5)
        self.uvis_d = tk.DoubleVar(value=3.0)
        ttk.Scale(left, from_=1.5, to=20, variable=self.uvis_d, orient='h', length=180).pack()
        
        tk.Button(left, text="▶ РАСЧИТАТЬ", command=self.run_uvis,
                 bg='#4a90d9', fg='white', relief=tk.FLAT, height=2).pack(fill=tk.X, pady=10)
        
        self.uvis_text = tk.Text(left, height=15, bg='#1a1a1a', fg='#00ff88',
                                font=('Consolas', 9), wrap=tk.WORD)
        self.uvis_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        right = ttk.Frame(parent)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.fig_uvis = Figure(figsize=(6, 7), facecolor='#1a1a1a', dpi=100)
        self.canvas_uvis = FigureCanvasTkAgg(self.fig_uvis, right)
        self.canvas_uvis.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_pl_tab(self, parent):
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
    
    def run_uvis(self):
        wl, ab = UVVisSpectrum.calculate_absorption(self.uvis_d.get())
        
        idx_max = np.argmax(ab)
        lambda_max = wl[idx_max]
        
        self.uvis_text.delete(1.0, tk.END)
        self.uvis_text.insert(1.0,
            f"UV-VIS СПЕКТР\n"
            f"{'='*30}\n"
            f"λmax: {lambda_max:.1f} нм\n"
            f"Eg: {1240/lambda_max:.3f} эВ\n")
        
        self.fig_uvis.clear()
        ax = self.fig_uvis.add_subplot(111)
        ax.plot(wl, ab, 'b-', lw=2)
        ax.fill_between(wl, ab, alpha=0.3, color='blue')
        ax.axvline(lambda_max, color='r', linestyle='--', alpha=0.5)
        ax.set_xlabel('Длина волны (нм)', color='white')
        ax.set_ylabel('Поглощение', color='white')
        ax.set_title('UV-Vis спектр', color='white')
        ax.set_facecolor('#2d2d2d')
        ax.tick_params(colors='white')
        self.fig_uvis.tight_layout()
        self.canvas_uvis.draw()
    
    def run_pl(self):
        wl, intensity, params = PLSpectrum.calculate_pl_spectrum(
            self.pl_d.get(), temp_C=self.pl_t.get())
        
        self.pl_text.delete(1.0, tk.END)
        self.pl_text.insert(1.0,
            f"PL СПЕКТР\n"
            f"{'='*30}\n"
            f"λem: {params['lambda_center_nm']:.1f} нм\n"
            f"FWHM: {params['fwhm_nm']:.1f} нм\n"
            f"QY: {params['quantum_yield']:.1%}\n")
        
        self.fig_pl.clear()
        ax = self.fig_pl.add_subplot(111)
        ax.plot(wl, intensity, 'g-', lw=2)
        ax.fill_between(wl, intensity, alpha=0.3, color='green')
        ax.axvline(params['lambda_center_nm'], color='r', linestyle='--', alpha=0.5)
        ax.set_xlabel('Длина волны (нм)', color='white')
        ax.set_ylabel('Интенсивность', color='white')
        ax.set_title('PL спектр', color='white')
        ax.set_facecolor('#2d2d2d')
        ax.tick_params(colors='white')
        self.fig_pl.tight_layout()
        self.canvas_pl.draw()
    
    def run_xrd(self):
        two_theta, intensity, params, peaks = XRDPattern.calculate_xrd_pattern(self.xrd_d.get())
        
        self.xrd_text.delete(1.0, tk.END)
        text_out = f"XRD АНАЛИЗ\n{'='*30}\n"
        for peak in peaks[:3]:
            text_out += f"\n{peak['hkl']}: 2θ={peak['two_theta_deg']:.2f}°"
        
        self.xrd_text.insert(1.0, text_out)
        
        self.fig_xrd.clear()
        ax = self.fig_xrd.add_subplot(111)
        ax.plot(two_theta, intensity, 'r-', lw=2)
        ax.fill_between(two_theta, intensity, alpha=0.3, color='red')
        ax.set_xlabel('2θ (градусы)', color='white')
        ax.set_ylabel('Интенсивность', color='white')
        ax.set_title('XRD паттерн', color='white')
        ax.set_facecolor('#2d2d2d')
        ax.tick_params(colors='white')
        self.fig_xrd.tight_layout()
        self.canvas_xrd.draw()
