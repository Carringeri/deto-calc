import matplotlib.ticker as ticker
import base64
import os
import numpy as np
import pandas as pd
import streamlit as st
from core.detonation import kamlet_jacobs, tnt_equivalent
from core.blast import sadovsky_dp_kpa
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import matplotlib
import matplotlib.pyplot as plt
import plotly.express as px

# --- НАСТРОЙКА СТРАНИЦЫ ---
st.set_page_config(page_title="DETO-CALC", page_icon="💥", layout="wide", initial_sidebar_state="collapsed")
# Скрываем верхнюю панель Streamlit
st.markdown("""
    <style>
    /* Скрываем верхнюю панель (header) */
    header {visibility: hidden;}
    /* Скрываем меню и футер (на всякий случай) */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# --- КАСТОМНЫЕ СТИЛИ (CSS) ---
st.markdown("""
    <style>
        /* Стили для заголовков разделов */
    h3 {
        color: #0F172A !important;
        font-weight: 600 !important;
        padding-bottom: 8px;
        border-bottom: 2px solid #E2E8F0;
        margin-bottom: 20px !important;
    }
    /* Убираем лишние отступы сверху */
    .block-container { padding-top: 1rem; padding-bottom: 2rem; }

    /* --- КРАСНАЯ КНОПКА (Сформировать отчет) --- */
    div.stButton > button {
        background-color: #a30106 !important;
        color: white !important;
        border-radius: 50px !important; 
        border: none !important;
        padding: 10px 30px !important;
        font-weight: 600 !important;
        font-size: 16px !important;
        transition: all 0.3s ease !important; /* Плавность анимации */
        box-shadow: 0 4px 6px rgba(0,0,0,0.1) !important;
    }

    div.stButton > button:hover {
        background-color: #7d0105 !important; 
        color: white !important;
        box-shadow: 0 8px 15px rgba(163, 1, 6, 0.3) !important;
        transform: translateY(-3px) !important; /* Вот это поднимает кнопку вверх! */
        border: none !important;
    }

    /* --- СЕРАЯ КНОПКА (Скачать отчет) --- */
    div.stDownloadButton > button {
        background-color: #6B7280 !important; 
        color: white !important;
        border-radius: 50px !important; 
        border: none !important;
        padding: 10px 30px !important;
        font-weight: 600 !important;
        font-size: 16px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1) !important;
    }

    div.stDownloadButton > button:hover {
        background-color: #4B5563 !important; 
        color: white !important;
        box-shadow: 0 8px 15px rgba(0,0,0,0.2) !important;
        transform: translateY(-3px) !important; /* Поднимаем и серую кнопку */
    }
        /* Стили для наших карточек */
    .metric-card {
        background-color: rgba(128, 128, 128, 0.05);
        padding: 15px;
        border-radius: 8px;
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-left: 4px solid #a30106;
        color: inherit;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
        transition: all 0.3s ease !important; /* Плавный переход */
    }

    /* Эффект при наведении */
    .metric-card:hover {
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05) !important;
        transform: translateY(-5px) !important; /* Поднимает карточку вверх на 5 пикселей */
        border-left: 4px solid #a30106 !important; /* Оставляет красную полоску */
    }
    </style>
""", unsafe_allow_html=True)

# --- ШАПКА САЙТА ---
# --- ФУНКЦИЯ ЗАГРУЗКИ ЛОГОТИПА ---
def get_logo_base64():
    if os.path.exists("logo.png"):
        with open("logo.png", "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

logo_b64 = get_logo_base64()

# --- КАСТОМНАЯ БЕЛАЯ ШАПКА САЙТА (НА ВСЮ ШИРИНУ) ---
header_html = f"""
    <style>
    /* Убираем отступы у главного контейнера Streamlit */
    .block-container {{
        padding-top: 0rem !important;
        padding-bottom: 2rem !important;
        padding-left: 0rem !important;
        padding-right: 0rem !important;
        max-width: 100% !important;
    }}

    /* Стили для нашей шапки */
    .custom-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        background-color: #FFFFFF;
        padding: 15px 40px; /* Отступы внутри шапки */
        width: 100%;
        box-sizing: border-box;
        border-bottom: 1px solid #E2E8F0; /* Тонкая линия снизу */
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.02);
    }}
    .header-left {{ display: flex; align-items: center; gap: 15px; }}
    .logo-img {{ height: 45px; object-fit: contain; max-width: 100%; }}
    .logo-placeholder {{ 
        height: 45px; width: 45px; border-radius: 8px; 
        background-color: #0F172A; color: white; 
        display: flex; align-items: center; justify-content: center; 
        font-weight: bold; font-size: 20px;
    }}
    .header-right {{ color: #64748B; font-size: 14px; text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }}

    /* Адаптивность для телефонов */
    @media (max-width: 768px) {{
        .custom-header {{
            justify-content: center;
            padding: 10px;
        }}
        .header-right {{
            display: none; 
        }}
        .logo-img {{
            height: 35px; 
        }}
    }}
    </style>

    <div class="custom-header">
        <div class="header-left">
            {f"<img src='data:image/png;base64,{logo_b64}' class='logo-img'>" if logo_b64 else "<div class='logo-placeholder'>DC</div>"}
        </div>
        <div class="header-right">
            Инженерный калькулятор
        </div>
    </div>
"""
st.markdown(header_html, unsafe_allow_html=True)

# --- ВАЖНО: возвращаем отступы для остального контента ---
st.markdown("""
    <style>
    /* Возвращаем боковые отступы для контента под шапкой */
    div[data-testid="stVerticalBlock"] > div:not(:first-child) {{
        padding-left: 3rem !important;
        padding-right: 3rem !important;
    }}
    </style>
""", unsafe_allow_html=True)

# --- ЗАГРУЗКА ДАННЫХ ---
df = pd.read_csv("data/explosives.csv")

# --- ВВОД ДАННЫХ ---
col1, col2 = st.columns(2)
with col1:
    st.markdown("#### Параметры заряда")
    name = st.selectbox("Взрывчатое вещество", df["name"])
    row = df[df["name"] == name].iloc[0]
    mass = st.number_input("Масса заряда, кг", 0.1, 1000.0, 5.0, step=1.0)

with col2:
    st.markdown("#### Условия среды")
    rho = st.slider("Плотность заряда, г/см³", 0.8, float(row["rho_max"]), float(row["rho_max"]))
    R = st.slider("Расстояние от центра, м", 1.0, 200.0, 20.0, step=1.0)

# --- РАСЧЕТЫ ---
D, P = kamlet_jacobs(rho, row["Q_cal_g"], row["N"], row["M"])
q = tnt_equivalent(mass, row["Q_cal_g"])
dp_at_R = sadovsky_dp_kpa(R, q)

st.markdown("---")

# --- ВЫВОД РЕЗУЛЬТАТОВ ---
st.markdown("#### Результаты расчета")
res_col1, res_col2, res_col3, res_col4 = st.columns(4)


def custom_metric(title, value, unit="", icon=""):
    st.markdown(f"""
        <div class="metric-card">
            <p style="margin: 0; font-size: 12px; opacity: 0.7; text-transform: uppercase; letter-spacing: 0.5px;">{icon} {title}</p>
            <p style="margin: 5px 0 0 0; font-size: 24px; font-weight: 600;">{value} <span style="font-size: 14px; font-weight: 400; opacity: 0.8;">{unit}</span></p>
        </div>
    """, unsafe_allow_html=True)

with res_col1:
    custom_metric("Скорость детонации", f"{D:.2f}", "км/с")
with res_col2:
    custom_metric("Давление Чепмена - Жуге", f"{P:.0f}", "кбар")
with res_col3:
    custom_metric("Тротиловый эквивалент", f"{q:.1f}", "кг")
with res_col4:
    custom_metric("ΔP на расстоянии", f"{dp_at_R:.1f}", "кПа")

st.markdown("<br>", unsafe_allow_html=True)

# --- ГРАФИК (АДАПТИВНЫЙ) ---
# --- ГРАФИК ---
Rs = np.linspace(1, 200, 200)
dps = [sadovsky_dp_kpa(r, q) for r in Rs]
chart_data = pd.DataFrame({"Расстояние, м": Rs, "ΔP, кПа": dps})

fig = px.line(chart_data, x="Расстояние, м", y="ΔP, кПа", log_y=True)

fig.update_layout(
    title="Зависимость избыточного давления от расстояния",
    template="streamlit",
    xaxis_title="Расстояние, м",
    yaxis_title="Избыточное давление, кПа",
    margin=dict(l=40, r=40, t=50, b=40),
    height=400,
    paper_bgcolor='rgba(255,255,255,1)', # Белый фон для графика
    plot_bgcolor='rgba(255,255,255,1)'
)

# Убираем мелкие цифры на осях
fig.update_yaxes(
    dtick=1,
    tickfont=dict(size=13),
    showgrid=True
)
fig.update_xaxes(tickfont=dict(size=13))
fig.update_traces(line_color='#a30106', line_width=3)

# --- ОБЕРТКА ДЛЯ ГРАФИКА (добавляет тень) ---
st.markdown('<div style="box-shadow: 0 4px 6px rgba(0,0,0,0.05); border-radius: 8px; padding: 10px; background-color: white;">', unsafe_allow_html=True)

# ВЫВОДИМ ГРАФИК ТОЛЬКО ОДИН РАЗ (с ключом)
st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False, 'showTips': False}, key="main_chart")

# Закрываем обертку
st.markdown('</div>', unsafe_allow_html=True)

# Подсказка
st.markdown("""
    <div style="background-color: #F1F5F9; padding: 10px 15px; border-radius: 6px; font-size: 13px; color: #475569; margin-top: 10px;">
        <b>Совет:</b> Вы можете зажать левую кнопку мыши и выделить область на графике для приближения. Двойной клик сбрасывает масштаб.
    </div>
""", unsafe_allow_html=True)

# ДОБАВЛЯЕМ ОТСТУП ВОТ ЗДЕСЬ:
st.markdown("<br><br>", unsafe_allow_html=True)

# --- БЛОК ЭКСПОРТА PDF ---
if st.button("Сформировать инженерный отчет (PDF)"):
    import datetime
    from reportlab.lib import colors
    from reportlab.lib.units import mm

    try:
        font_path = matplotlib.get_data_path() + '/fonts/ttf/DejaVuSans.ttf'
        pdfmetrics.registerFont(TTFont('DejaVu', font_path))
        font_name = 'DejaVu'
    except:
        font_name = 'Helvetica'

    # --- 1. ГРАФИК (адаптирован под PDF) ---
    fig_pdf, ax = plt.subplots(figsize=(8, 4))
    ax.plot(Rs, dps, color='#a30106', linewidth=2)  # Сделали линию фирменного красного цвета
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
    plt.savefig(img_buf, format='png', dpi=200, bbox_inches='tight')  # Подняли качество до 200 dpi
    plt.close(fig_pdf)
    img_buf.seek(0)

    # --- 2. СОЗДАНИЕ PDF ---
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # --- 3. ШАПКА ---
    # Фирменная красная полоса
    c.setFillColorRGB(0.64, 0.0, 0.02)
    c.rect(0, height - 10, width, 10, fill=1, stroke=0)

    # Логотип
    if os.path.exists("logo.png"):
        try:
            c.drawImage("logo.png", 40, height - 80, width=160, height=50, preserveAspectRatio=True, mask='auto')
        except:
            pass

    # Заголовок
    c.setFillColorRGB(0.1, 0.1, 0.1)
    c.setFont(font_name, 16)
    c.drawString(40, height - 110, "Отчет: Экспресс-оценка параметров взрыва")

    # Дата генерации
    c.setFont(font_name, 10)
    c.setFillColorRGB(0.4, 0.4, 0.4)
    current_date = datetime.datetime.now().strftime("%d.%m.%Y")
    c.drawString(40, height - 125, f"Дата генерации: {current_date}")

    # Разделительная линия
    c.setStrokeColorRGB(0.8, 0.8, 0.8)
    c.setLineWidth(1)
    c.line(40, height - 140, width - 40, height - 140)

    # --- 4. ДАННЫЕ ---
    c.setFillColorRGB(0, 0, 0)

    # Блок 1
    c.setFont(font_name, 12)
    c.drawString(40, height - 175, "1. ИСХОДНЫЕ ДАННЫЕ:")
    c.setFont(font_name, 11)
    c.drawString(50, height - 195, f"• Взрывчатое вещество: {name}")
    c.drawString(50, height - 210, f"• Масса заряда: {mass} кг")
    c.drawString(50, height - 225, f"• Плотность заряда: {rho:.2f} г/см³")

    # Блок 2
    c.setFont(font_name, 12)
    c.drawString(40, height - 265, "2. РЕЗУЛЬТАТЫ РАСЧЕТА:")
    c.setFont(font_name, 11)
    c.drawString(50, height - 285, f"• Скорость детонации: {D:.2f} км/с")
    c.drawString(50, height - 300, f"• Давление Чепмена - Жуге: {P:.0f} кбар")
    c.drawString(50, height - 315, f"• Тротиловый эквивалент: {q:.1f} кг")

    # Блок 3 (Главный результат - в рамке)
    c.setStrokeColorRGB(0.64, 0.0, 0.02)  # Фирменный красный
    c.setLineWidth(1.5)
    c.rect(40, height - 360, 510, 30, fill=0, stroke=1)
    c.setFont(font_name, 12)
    c.drawString(50, height - 350, f"Избыточное давление на R = {R:.0f} м: {dp_at_R:.1f} кПа")

    # --- 5. ГРАФИК ---
    c.setFillColorRGB(0, 0, 0)
    c.setFont(font_name, 12)
    c.drawString(40, height - 400, "3. ГРАФИЧЕСКАЯ ЗАВИСИМОСТЬ:")
    # Размещаем график (ширина 500, высота 280, центрируем по ширине A4)
    c.drawImage(ImageReader(img_buf), 45, height - 680, width=500, height=280)

    # --- 6. ПОДВАЛ ---
    # Рисуем серую линию над подвалом
    c.setStrokeColorRGB(0.8, 0.8, 0.8)
    c.line(40, 60, width - 40, 60)

    c.setFont(font_name, 9)
    c.setFillColorRGB(0.5, 0.5, 0.5)
    c.drawString(40, 45, "Документ сформирован автоматически.")
    c.drawString(40, 30, "DETO-CALC © 2026. Все расчеты носят оценочный характер.")
    c.drawRightString(width - 40, 45, "Инженерный калькулятор физики взрыва")
    c.drawRightString(width - 40, 30, "deto-calc.streamlit.app")

    c.save()

    st.download_button(label="Скачать отчет", data=buf.getvalue(), file_name="deto-calc-report.pdf",
                       mime="application/pdf")
# --- ПОДВАЛ САЙТА ---
st.markdown("---")
st.markdown("""
    <div style="text-align: center; color: #64748B; font-size: 12px; padding: 20px 0;">
        <p><b>DETO-CALC</b> © 2026. Инженерный калькулятор физики взрыва.</p>
        <p>Все расчеты основаны на открытых верифицированных методиках (Камлет-Джекобс, Садовский). <br> 
        Программа не является конструкторской документацией и носит оценочный характер.</p>
    </div>
""", unsafe_allow_html=True)