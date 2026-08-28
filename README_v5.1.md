# 🔬 QUANTUM DOT LAB v5.1 - ПОЛНАЯ ПРОГРАММА СИНТЕЗА КТ

**Версия**: 5.1 ALPHA
**Статус**: ✅ В активной разработке
**Последнее обновление**: 2025-08-28

## 📋 Содержание

- [Возможности](#возможности)
- [Установка](#установка)
- [Использование](#использование)
- [Модули](#модули)
- [Примеры](#примеры)

## 🎯 Возможности

### 🔧 **17 модулей** (v5.0 ядро + v5.1 новое)

**v5.0 базовые модули** (1-17):
1. 🔬 Калькулятор
2. 🎨 3D Визуализация
3. 🔬 DFT интеграция
4. 📈 Графики реального времени
5. ⚡ Пакетный режим
6. 🔬 Микроскопия (SEM/TEM/AFM/STM)
7. 🧠 Машинное обучение (генетика)
8. 📈 Кинетика роста
9. 🧬 Генетическая оптимизация
10. 🔬 Эксперимент
11. 📄 Отчёты
12. 📚 Библиотека материалов
13. 📝 Научные статьи
14. 🧪 Виртуальная лаборатория
15. 🔬 Атомное замещение
16. 🧪 Многокомпонентное легирование
17. 🔧 Конструктор решётки

**v5.1 новые модули** (18-21) ✨:
18. 🧪 **Синтез горячего впрыска** + кинетика Ла Мера
19. 🔬 **Спектроскопия** (UV-Vis, PL, XRD, TEM)
20. 🧠 **Нейросетевой предиктор** (PyTorch)
21. 🎯 **Байесовская оптимизация** (Парето)

### 📊 **58 лигандов** в базе данных

### 🎨 **5 тем оформления**
- Тёмная
- Светлая
- Океан
- Закат
- Лес

## 💾 Установка

```bash
# Клонирование
git clone https://github.com/Dimka0918/quantum_dot_studio.git
cd quantum_dot_studio

# Установка зависимостей (v5.1)
pip install -r requirements_v5.1.txt

# Опционально: GPU поддержка (CUDA)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Запуск
python3 quantum_dot_studio.py
```

## 🚀 Использование

### Быстрый старт

```python
from synthesis_module_18 import HotInjectionSynthesis

# Симуляция синтеза
synth = HotInjectionSynthesis()
result = synth.hot_injection_kinetics(
    precursor_conc_M=0.2,
    injection_temp_C=180,
    growth_temp_C=210,
    growth_time_min=5
)

print(f"Диаметр КТ: {result['final_diameter_nm']:.2f} нм")
print(f"Выход синтеза: {result['yield_percent']:.1f} %")
```

### Спектроскопия

```python
from spectroscopy_module_19 import UVVisSpectrum, PLSpectrum

# UV-Vis поглощение
wl, absorption = UVVisSpectrum.calculate_absorption(d_nm=3.5)

# PL эмиссия
wl_em, intensity, params = PLSpectrum.calculate_pl_spectrum(
    d_nm=3.5,
    temp_C=25
)
```

### Machine Learning

```python
from neural_predictor_module_20 import NeuralQDPredictor

# Создание и обучение предиктора
model = NeuralQDPredictor()
model.build_model()
loss = model.train_on_history(history_data, epochs=50)

# Предсказание
result = model.predict(d=3.5, t=25, c=10, ph=7)
```

### Оптимизация

```python
from bayesian_optimizer_module_21 import BayesianOptimizer

# Многокритериальная оптимизация
opt = BayesianOptimizer()
result = opt.optimize(n_iterations=50)
```

## 🎛️ Модули

### Модуль 18: Синтез
- ✅ Горячий впрыск (Hot Injection)
- ✅ Кинетика Ла Мера
- ✅ Температурные профили
- ✅ Расчёт выхода синтеза
- ✅ Управление рецептами

### Модуль 19: Спектроскопия
- ✅ UV-Vis (Beer-Lambert)
- ✅ PL (Gaussian profiles + Stokes shift)
- ✅ XRD (Scherrer equation)
- ✅ TEM (морфология)

### Модуль 20: ML Предиктор
- ✅ Нейросеть (PyTorch)
- ✅ Fine-tuning на истории
- ✅ GPU поддержка
- ✅ Uncertainty estimation

### Модуль 21: Оптимизация
- ✅ Байесовская оптимизация
- ✅ Фронт Парето
- ✅ Multi-objective

## 📚 Примеры

См. директорию `notebooks/` для Jupyter примеров:
- `quick_start.ipynb` - быстрый старт
- `calibration.ipynb` - калибровка на данных PubChem
- `optimization.ipynb` - полный пример оптимизации

## 🔗 API REST (в разработке)

```bash
# Запуск API сервера
python api/app.py

# Локальный адрес
http://localhost:5000/api/calculate
```

## 📦 Docker (в разработке)

```bash
docker-compose up
```

## 📄 Лицензия

MIT License

## 👥 Авторы

Quantum Dot Research Team

## 🤝 Контрибьютинг

Приветствуются pull requests!

---

**Статус v5.1**: Модули 18-21 готовы! 🎉

Следующие этапы:
- REST API интеграция
- PostgreSQL поддержка
- Docker контейнер
- Полная документация
- CI/CD pipeline
