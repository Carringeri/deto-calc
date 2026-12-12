import numpy as np
import pandas as pd
import streamlit as st
from core.detonation import kamlet_jacobs, tnt_equivalent
from core.blast import sadovsky_dp_kpa
import io
import os
import base64
import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import matplotlib
import matplotlib.pyplot as plt
import plotly.express as px
# --- ИНИЦИАЛИЗАЦИЯ ПЕРЕМЕННЫХ СЕССИИ ---
if 'is_pro' not in st.session_state:
    st.session_state.is_pro = False
if 'show_pricing' not in st.session_state:
    st.session_state.show_pricing = False

# --- НАСТРОЙКА СТРАНИЦЫ ---
st.set_page_config(page_title="DETO-CALC", page_icon="💥", layout="wide", initial_sidebar_state="collapsed")

# --- ГЛОБАЛЬНЫЕ СТИЛИ (CSS) ---
st.markdown("""
    <style>
        /* Скрываем нативную кнопку, которая открывает окно */
    div.stButton > button[kind="secondary"] {
        display: none !important;
    }
    /* Убираем верхнюю панель Streamlit */
    header[data-testid="stHeader"] { display: none !important; }

    /* Настройка контейнера */
    .block-container { 
        padding-top: 0rem !important; 
        padding-bottom: 2rem !important;
        max-width: 100% !important;
    }

    /* Стили для карточек (анимация) */
    .metric-card {
        background-color: #FFFFFF; /* Делаем белый фон, как у графика */
        padding: 15px;
        border-radius: 8px;
        border: 1px solid #E2E8F0; /* Такая же серая рамка */
        border-left: 4px solid #a30106; /* Красная полоса */
        color: inherit;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02); /* Легкая тень */
        transition: all 0.3s ease !important;
    }
    .metric-card:hover {
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05) !important;
        transform: translateY(-5px) !important;
    }

    /* Кнопки (в виде таблетки и с анимацией) */
    div.stButton > button, div.stDownloadButton > button {
        border-radius: 50px !important; 
        padding: 10px 30px !important;
        font-weight: 600 !important;
        font-size: 16px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1) !important;
        border: none !important;
    }
    div.stButton > button { background-color: #a30106 !important; color: white !important; }
    div.stDownloadButton > button { background-color: #6B7280 !important; color: white !important; }

    div.stButton > button:hover, div.stDownloadButton > button:hover {
        transform: translateY(-3px) !important;
    }
    div.stButton > button:hover { background-color: #7d0105 !important; color: white !important; box-shadow: 0 8px 15px rgba(163, 1, 6, 0.3) !important; }
    div.stDownloadButton > button:hover { background-color: #4B5563 !important; color: white !important; box-shadow: 0 8px 15px rgba(0,0,0,0.2) !important; }
        /* --- СТИЛИ ДЛЯ АНИМИРОВАННОГО ПЕРЕКЛЮЧАТЕЛЯ --- */
    /* Скрываем стандартные кружочки radio button */
    div[role="radiogroup"] {
        flex-direction: row;
        background-color: #E2E8F0; /* Серый фон для всей капсулы */
        border-radius: 50px;
        padding: 4px;
        display: inline-flex;
        border: 1px solid #CBD5E1;
        box-shadow: inset 0 2px 4px rgba(0,0,0,0.05);
    }
    
    /* Скрываем сами точки */
    div[role="radiogroup"] label > div:first-child {
        display: none !important;
    }

    /* Стили для текста внутри переключателя */
    div[role="radiogroup"] label {
        position: relative;
        z-index: 2;
        padding: 8px 20px !important;
        margin: 0 !important;
        border-radius: 50px;
        cursor: pointer;
        transition: all 0.3s ease;
        color: #64748B;
        font-weight: 600;
    }

    /* Цвет текста при наведении */
    div[role="radiogroup"] label:hover {
        color: #0F172A;
    }

    /* Анимация активного текста */
    div[role="radiogroup"] label[data-checked="true"] {
        color: #FFFFFF !important; /* Белый текст на красном фоне */
        background-color: #a30106 !important; /* Ваш фирменный красный */
        box-shadow: 0 2px 4px rgba(163, 1, 6, 0.3);
    }
    
        .pro-btn {
        background-color: #a30106; 
        color: white !important; /* Принудительно делаем текст белым */
        text-decoration: none !important; /* Убираем подчеркивание */
        padding: 8px 16px; 
        border-radius: 50px; 
        font-size: 13px; 
        font-weight: bold; 
        box-shadow: 0 2px 4px rgba(163,1,6,0.2);
        transition: all 0.3s ease;
        display: inline-block;
    }
    .pro-btn:hover { 
        background-color: #7d0105; 
        color: white !important; 
        text-decoration: none !important;
    }
        /* --- АДАПТАЦИЯ ДЛЯ МОБИЛЬНЫХ ТЕЛЕФОНОВ --- */
    @media (max-width: 768px) {
        /* Уменьшаем отступы по бокам */
        .block-container {
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            padding-top: 1rem !important;
        }
        
        /* Делаем заголовки чуть меньше */
        h2, h3 {
            font-size: 20px !important;
        }
        
        /* Уменьшаем отступы внутри карточек */
        .metric-card {
            padding: 10px !important;
        }
        .metric-card p:first-child {
            font-size: 10px !important; /* Мелкий текст (название метрики) */
        }
        .metric-card p:last-child {
            font-size: 20px !important; /* Крупные цифры */
        }

        /* Делаем график чуть ниже на телефоне */
        div[data-testid="stPlotlyChart"] {
            height: 300px !important;
        }

        /* Уменьшаем кнопку в шапке (на случай если она снова сломается) */
        .pro-btn {
            font-size: 11px !important;
            padding: 6px 10px !important;
        }
    }
    </style>
""", unsafe_allow_html=True)

# 2. Создаем кнопку (теперь она видимая, но маленькая)
st.markdown("""
    <style>
    /* Стили для маленькой кнопки в углу */
    div.stButton > button[key="secret_btn"] {
        position: fixed;
        bottom: 20px;
        left: 20px;
        width: 30px;
        height: 30px;
        border-radius: 50%; /* Делаем круглой */
        background-color: #a30106; /* Ваш фирменный красный */
        color: white;
        font-size: 14px;
        font-weight: bold;
        border: none;
        box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        z-index: 9999;
        padding: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.3s;
    }
    div.stButton > button[key="secret_btn"]:hover {
        transform: scale(1.1); /* Увеличивается при наведении */
        background-color: #7d0105;
    }
    </style>
""", unsafe_allow_html=True)

# Выводим кнопку (текст внутри кнопки)
if st.button("?", key="secret_btn"):
    show_secret_image()

# --- ЛОГОТИП И ШАПКА ---
def get_logo_base64():
    if os.path.exists("logo.png"):
        with open("logo.png", "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""
logo_b64 = get_logo_base64()

# Формируем кусочек с логотипом (обернутый в ссылку для перезагрузки)
if logo_b64:
    logo_html = f"<a href='?reload=true' target='_self'><img src='data:image/png;base64,{logo_b64}' class='logo-img'></a>"
else:
    logo_html = "<a href='?reload=true' target='_self'><div class='logo-placeholder'>DC</div></a>"

# Формируем кусочек с кнопкой (если не Pro)
if st.session_state.is_pro:
    btn_html = "<span class='pro-badge'>PRO</span>"
else:
    btn_html = "<a id='pro-btn-link' href='#' class='pro-btn'>Перейти на Pro (990 ₽/мес)</a>"

# Собираем финальный HTML без f-строки, чтобы избежать ошибок со скобками
header_html = """
    <style>
    /* --- СТИЛИ ДЛЯ ПК --- */
    .custom-header {
        display: flex; align-items: center; justify-content: space-between;
        background-color: #FFFFFF; padding: 15px 40px;
        width: 100vw; position: relative; left: 50%; right: 50%;
        margin-left: -50vw; margin-right: -50vw; box-sizing: border-box;
        border-bottom: 1px solid #E2E8F0; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.02);
        margin-bottom: 20px;
    }
    .header-left { display: flex; align-items: center; gap: 15px; }
    .logo-img { height: 45px; object-fit: contain; max-width: 100%; }
    .logo-placeholder { height: 45px; width: 45px; border-radius: 8px; background-color: #0F172A; color: white; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 20px; }

    .header-right { display: flex; align-items: center; gap: 20px; }
    .header-text { color: #64748B; font-size: 14px; text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }

    .pro-btn {
        background-color: #a30106; 
        color: white !important; 
        text-decoration: none !important;
        padding: 8px 16px; 
        border-radius: 50px !important; 
        font-size: 13px; 
        font-weight: bold; 
        box-shadow: 0 2px 4px rgba(163,1,6,0.2); 
        transition: all 0.3s ease; /* Плавность анимации */
        display: inline-block;
        white-space: nowrap;
        border: none !important; 
        outline: none !important; 
    }
    
    /* Эффект при наведении */
    .pro-btn:hover, .pro-btn:active, .pro-btn:focus {
        background-color: #7d0105; 
        color: white !important;
        text-decoration: none !important;
        border-radius: 50px !important; 
        border: none !important;
        outline: none !important;
        transform: translateY(-3px) !important; /* Поднимаем кнопку вверх на 3 пикселя */
        box-shadow: 0 6px 12px rgba(163, 1, 6, 0.3) !important; /* Усиливаем тень для объема */
    }
    .pro-btn:hover { background-color: #7d0105; }
    .pro-badge {
        background-color: #a30106; color: white; padding: 4px 12px; border-radius: 5px; 
        font-weight: bold; font-size: 14px; margin-left: 10px; display: inline-block;
    }

        /* --- СТИЛИ ДЛЯ ТЕЛЕФОНОВ (Ширина меньше 768px) --- */
    @media (max-width: 768px) {
        /* Стили для шапки */
        .custom-header {
            padding: 10px 15px; 
        }
        .header-text {
            display: none; 
        }
        .logo-img {
            height: 35px; 
        }
        .pro-btn {
            padding: 6px 10px; 
            font-size: 11px; 
            white-space: nowrap; 
        }

        /* --- ДОБАВЛЯЕМ АДАПТАЦИЮ ДЛЯ КАРТОЧЕК И ГРАФИКА --- */
        
        /* Уменьшаем отступы по бокам */
        .block-container {
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            padding-top: 1rem !important;
        }
        
        /* Делаем карточки компактнее */
        .metric-card {
            padding: 10px !important;
        }
        .metric-card p:first-child {
            font-size: 10px !important; /* Мелкий текст (название метрики) */
        }
        .metric-card p:last-child {
            font-size: 20px !important; /* Крупные цифры */
        }

        /* Делаем график чуть ниже на телефоне */
        div[data-testid="stPlotlyChart"] {
            height: 350px !important;
        }
    }
    </style>

    <div class="custom-header">
        <div class="header-left">
            """ + logo_html + """
        </div>
        <div class="header-right">
            <span class="header-text">Инженерный калькулятор</span>
            """ + btn_html + """
        </div>
    </div>
"""
st.markdown(header_html, unsafe_allow_html=True)

import streamlit.components.v1 as components

# --- НЕВИДИМЫЙ МОСТ ДЛЯ КНОПКИ В ШАПКЕ ---
components.html(
    """
    <script>
    const proBtn = window.parent.document.getElementById('pro-btn-link');
    if (proBtn) {
        proBtn.addEventListener('click', function(e) {
            e.preventDefault(); 
            const hiddenBtn = window.parent.document.querySelector('button[kind="secondary"]');
            if (hiddenBtn) {
                hiddenBtn.click();
            }
        });
    }
    </script>
    """,
    height=0,
    width=0,
)

# Скрытая кнопка Streamlit, которая реально открывает окно
if st.button("Открыть тарифы", key="hidden_pricing_btn"):
    st.session_state.show_pricing = True
    st.rerun()

# Небольшой отступ перед контентом
st.markdown("<br>", unsafe_allow_html=True)

# --- ОБРАБОТКА НАЖАТИЯ НА ПЕРЕКЛЮЧАТЕЛЬ ---
# Читаем параметры из ссылки (URL) и меняем состояние
query_params = st.query_params
if "mode" in query_params:
    if query_params["mode"] == "pro":
        st.session_state.is_pro = True
    else:
        st.session_state.is_pro = False
# --- ОСНОВНОЙ КОНТЕНТ (возвращаем отступы) ---

df = pd.read_csv("data/explosives.csv")

col1, col2 = st.columns(2)
with col1:
    st.markdown("#### Параметры заряда")

    # Создаем список всех ВВ. Если Free-версия, добавляем замочки
    if not st.session_state.is_pro:
        options = []
        for index, row_data in df.iterrows():
            if row_data["name"] in ["Тротил", "Гексоген"]:
                options.append(row_data["name"])
            else:
                options.append(f"🔒 {row_data['name']} (Pro)")
    else:
        options = df["name"].tolist()

    # Выводим selectbox с нашим списком
    selected_option = st.selectbox("Взрывчатое вещество", options)

    # Проверяем, не выбрал ли пользователь заблокированный пункт
    if "🔒" in selected_option:
        st.warning(
            "⚠️ Это взрывчатое вещество доступно только в Pro-версии. Выберите Тротил или Гексоген (или включите Pro-режим).")
        name = "Тротил"  # Принудительно ставим Тротил для расчетов
    else:
        name = selected_option.replace(" (Pro)", "")

    # Берем строку с данными
    row = df[df["name"] == name].iloc[0]
    mass = st.number_input("Масса заряда, кг", 0.1, 1000.0, 5.0, step=1.0)

with col2:
    st.markdown("#### Условия среды")
    rho = st.slider("Плотность заряда, г/см³", 0.8, float(row["rho_max"]), float(row["rho_max"]))
    R = st.slider("Расстояние от центра, м", 1.0, 200.0, 20.0, step=1.0)

D, P = kamlet_jacobs(rho, row["Q_cal_g"], row["N"], row["M"])
q = tnt_equivalent(mass, row["Q_cal_g"])
dp_at_R = sadovsky_dp_kpa(R, q)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("#### Результаты расчета")
res_col1, res_col2, res_col3, res_col4 = st.columns(4)


def custom_metric(title, value, unit=""):
    st.markdown(f"""
        <div class="metric-card">
            <p style="margin: 0; font-size: 12px; opacity: 0.7; text-transform: uppercase; letter-spacing: 0.5px;">{title}</p>
            <p style="margin: 5px 0 0 0; font-size: 24px; font-weight: 600;">{value} <span style="font-size: 14px; font-weight: 400; opacity: 0.8;">{unit}</span></p>
        </div>
    """, unsafe_allow_html=True)


with res_col1: custom_metric("Скорость детонации", f"{D:.2f}", "км/с")
with res_col2: custom_metric("Давление Чепмена - Жуге", f"{P:.0f}", "кбар")
with res_col3: custom_metric("Тротиловый эквивалент", f"{q:.1f}", "кг")
with res_col4: custom_metric("ΔP на расстоянии", f"{dp_at_R:.1f}", "кПа")

st.markdown("<br>", unsafe_allow_html=True)

# --- ГРАФИК ---
Rs = np.linspace(1, 200, 200)
dps = [sadovsky_dp_kpa(r, q) for r in Rs]
chart_data = pd.DataFrame({"Расстояние, м": Rs, "ΔP, кПа": dps})

fig = px.line(chart_data, x="Расстояние, м", y="ΔP, кПа", log_y=True)

fig.update_layout(
    title=dict(
        text="   Зависимость избыточного давления от расстояния", # Вернули в одну строку для ПК
        font=dict(size=16)
    ),
    template="streamlit",
    xaxis_title="Расстояние, м",
    yaxis_title="Избыточное давление, кПа",
    # Используем автоподстройку отступов
    margin=dict(l=60, r=20, t=50, b=40),
    height=450, # Вернули нормальную высоту для ПК
    paper_bgcolor='#FFFFFF',
    plot_bgcolor='#FFFFFF',
    yaxis2=dict(overlaying='y', side='right', showgrid=False, zeroline=False, visible=False),
    dragmode=False
)

fig.update_yaxes(
    dtick=1,
    tickfont=dict(size=11), # Чуть уменьшили шрифт цифр
    showgrid=True,
    gridcolor='#E2E8F0',
    fixedrange=True
)
fig.update_xaxes(
    tickfont=dict(size=11),
    gridcolor='#E2E8F0',
    fixedrange=True
)
fig.update_traces(line_color='#a30106', line_width=3)
# --- СТИЛИЗАЦИЯ ---
st.markdown("""
    <style>
    div[data-testid="stPlotlyChart"] {
        background-color: #FFFFFF;
        border-radius: 8px;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #a30106; 
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
        margin-bottom: 20px;
        overflow: hidden; 
    }
    </style>
""", unsafe_allow_html=True)

# Выводим график
st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False, 'showTips': False, 'scrollZoom': False},
                key="main_chart")

# --- БЛОК ЭКСПОРТА PDF ---
st.markdown("<br>", unsafe_allow_html=True)

if st.session_state.is_pro:
    # В Pro-версии показываем кнопку
    if st.button("Сформировать инженерный отчет (PDF)", type="primary"):

        # --- 1. ГРАФИК ДЛЯ PDF ---
        try:
            font_path = matplotlib.get_data_path() + '/fonts/ttf/DejaVuSans.ttf'
            pdfmetrics.registerFont(TTFont('DejaVu', font_path))
            font_name = 'DejaVu'
        except:
            font_name = 'Helvetica'

        fig_pdf, ax = plt.subplots(figsize=(8, 4))
        ax.plot(Rs, dps, color='#a30106', linewidth=2)
        ax.set_yscale('log')
        ax.set_ylim(1, max(dps) * 2)
        ax.set_title("Зависимость избыточного давления от расстояния", fontname=font_name, fontsize=12)
        ax.set_xlabel("Расстояние, м", fontname=font_name, fontsize=10)
        ax.set_ylabel("Избыточное давление, кПа (лог. шкала)", fontname=font_name, fontsize=10)

        import matplotlib.ticker as ticker

        ax.yaxis.set_major_locator(ticker.LogLocator(base=10.0, numticks=10))
        ax.yaxis.set_minor_locator(ticker.NullLocator())
        ax.grid(True, which="major", linestyle='--', alpha=0.5)
        ax.grid(False, which="minor")

        img_buf = io.BytesIO()
        plt.savefig(img_buf, format='png', dpi=200, bbox_inches='tight')
        plt.close(fig_pdf)
        img_buf.seek(0)

        # --- 2. СОЗДАНИЕ PDF ---
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        width, height = A4

        # Шапка PDF
        c.setFillColorRGB(0.64, 0.0, 0.02)
        c.rect(0, height - 10, width, 10, fill=1, stroke=0)
        if os.path.exists("logo.png"):
            try:
                c.drawImage("logo.png", 40, height - 80, width=160, height=50, preserveAspectRatio=True, mask='auto')
            except:
                pass

        # Заголовок
        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.setFont(font_name, 16)
        c.drawString(40, height - 110, "Отчет: Экспресс-оценка параметров взрыва")

        # Дата
        c.setFont(font_name, 10)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        import datetime

        current_date = datetime.datetime.now().strftime("%d.%m.%Y")
        c.drawString(40, height - 125, f"Дата генерации: {current_date}")

        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.line(40, height - 140, width - 40, height - 140)

        # Блок Исходные данные
        c.setFillColorRGB(0, 0, 0)
        c.setFont(font_name, 12)
        c.drawString(40, height - 175, "1. ИСХОДНЫЕ ДАННЫЕ:")
        c.setFont(font_name, 11)
        c.drawString(50, height - 195, f"• Взрывчатое вещество: {name}")
        c.drawString(50, height - 210, f"• Масса заряда: {mass} кг")
        c.drawString(50, height - 225, f"• Плотность заряда: {rho:.2f} г/см³")

        # Блок Результаты
        c.setFont(font_name, 12)
        c.drawString(40, height - 265, "2. РЕЗУЛЬТАТЫ РАСЧЕТА:")
        c.setFont(font_name, 11)
        c.drawString(50, height - 285, f"• Скорость детонации: {D:.2f} км/с")
        c.drawString(50, height - 300, f"• Давление Чепмена - Жуге: {P:.0f} кбар")
        c.drawString(50, height - 315, f"• Тротиловый эквивалент: {q:.1f} кг")

        # Главный результат (в красной рамке)
        c.setStrokeColorRGB(0.64, 0.0, 0.02)
        c.setLineWidth(1.5)
        c.rect(40, height - 360, 510, 30, fill=0, stroke=1)
        c.setFont(font_name, 12)
        c.drawString(50, height - 350, f"Избыточное давление на R = {R:.0f} м: {dp_at_R:.1f} кПа")

        # График
        c.setFillColorRGB(0, 0, 0)
        c.setFont(font_name, 12)
        c.drawString(40, height - 400, "3. ГРАФИЧЕСКАЯ ЗАВИСИМОСТЬ:")
        c.drawImage(ImageReader(img_buf), 45, height - 680, width=500, height=280)

        # Подвал PDF
        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.line(40, 60, width - 40, 60)
        c.setFont(font_name, 9)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        c.drawString(40, 45, "Документ сформирован автоматически.")
        c.drawString(40, 30, "DETO-CALC © 2026. Все расчеты носят оценочный характер.")
        c.drawRightString(width - 40, 45, "Инженерный калькулятор физики взрыва")
        c.drawRightString(width - 40, 30, "deto-calc.streamlit.app")

        c.save()

        # Кнопка скачивания
        st.download_button(label="Скачать отчет", data=buf.getvalue(), file_name="deto-calc-report.pdf",
                           mime="application/pdf")

else:
    # В Free-версии показываем предупреждение
    st.warning("🔒 Экспорт в PDF доступен только в Pro-версии. Оформите подписку за 990 ₽/мес.")


# --- ПОДВАЛ САЙТА ---
st.markdown("---")
st.markdown("""
    <div style="text-align: center; color: #64748B; font-size: 12px; padding: 20px 0;">
        <p><b>DETO-CALC</b> © 2026. Инженерный калькулятор физики взрыва.</p>
        <p>Все расчеты основаны на открытых верифицированных методиках. Программа не является конструкторской документацией и носит оценочный характер.</p>
    </div>
""", unsafe_allow_html=True)


# --- МОДАЛЬНОЕ ОКНО С ТАРИФАМИ ---
@st.dialog("Подписка DETO-CALC Pro")
def show_pricing_modal():
    st.markdown("### 990 ₽ / мес")
    st.caption("Полный доступ ко всем возможностям инженерного калькулятора:")

    # Красивые галочки для преимуществ
    st.markdown("""
        * ✅ **Все взрывчатые вещества** (Октоген, ТЭН, Нитроглицерин и др.)
        * ✅ **Экспорт в PDF** (генерация инженерных отчетов)
        * ✅ **Приоритетная поддержка**
    """)

    st.markdown("<br>", unsafe_allow_html=True)

    # Кнопка покупки на всю ширину
    if st.button("Оформить Pro", type="primary", use_container_width=True):
        st.session_state.is_pro = True  # Включаем Pro
        st.session_state.show_pricing = False  # Закрываем окно
        st.rerun()  # Обновляем страницу
if st.session_state.get("show_pricing", False):
    show_pricing_modal()




# --- СЕКРЕТНАЯ КНОПКА И ОКНО С КАРТИНКОЙ ---

# 1. Создаем функцию для модального окна с картинкой
@st.dialog(" ") # Оставляем заголовок пустым для красоты
def show_secret_image():
    # Проверяем, есть ли файл, чтобы не было ошибки
    if os.path.exists("secret.png"):
        st.image("secret.png", use_container_width=True)
    else:
        st.error("Картинка secret.png не найдена в папке проекта!")

# 2. Создаем невидимую кнопку
# Используем CSS, чтобы сделать её прозрачной и положить в левый нижний угол
st.markdown("""
    <style>
    /* Стили для невидимой кнопки */
    div.stButton > button[key="secret_btn"] {
        position: fixed;
        bottom: 10px;
        left: 10px;
        width: 50px;
        height: 50px;
        opacity: 0; /* Полная прозрачность */
        z-index: 9999;
        cursor: default;
    }
    </style>
""", unsafe_allow_html=True)

# Выводим кнопку (текст не важен, так как она прозрачная)
if st.button("Секрет", key="secret_btn"):
    show_secret_image()