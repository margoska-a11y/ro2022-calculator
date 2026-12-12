import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. НАЛАШТУВАННЯ СТОРІНКИ STREAMLIT
# ==========================================
st.set_page_config(
    page_title="RO-2022 Calculator",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 2. ОРИГІНАЛЬНІ ФУНКЦІЇ РОЗРАХУНКУ (PYTHON)
# ==========================================
def zmishyvach(Gr, Ck, Ci, Gv):
    """
    Змішувач живильної води та потоку рециркуляції.
    Обчислює витрату свіжої живильної води (Gi) та концентрацію суміші (Cv).
    """
    Gi = Gv - Gr
    Cv = (Gr * Ck + Gi * Ci) / Gv
    return Gi, Cv

def rozdiluvach(Gk, Xr):
    """
    Розділювач концентрату на потік рециркуляції (Gr) та скид (Gs).
    """
    Gr = Gk * Xr
    Gs = Gk - Gr
    return Gr, Gs

def membrana(Gv, Cv, Xz, Xp):
    """
    Мембранний модуль зворотного осмосу.
    Обчислює параметри пермеату (Gp, Cp) та концентрату (Gk, Ck).
    """
    Gp = Gv * Xp
    Gk = Gv - Gp
    Cp = Cv * (1 - Xz)
    if Gk == 0:
        Ck = 0.0
    else:
        Ck = (Gv * Cv - Gp * Cp) / Gk
    return Gp, Cp, Gk, Ck

def zmish2(Gr1, Ck1, Gr2, Ck2):
    """
    Змішувач двох потоків рециркуляції для двоступеневої системи.
    """
    Gr = Gr1 + Gr2
    if Gr == 0:
        Ck = 0.0
    else:
        Ck = (Gr1 * Ck1 + Gr2 * Ck2) / Gr
    return Gr, Ck

# ==========================================
# 3. ЗАГОЛОВОК ТА ОПИС ІНТЕРФЕЙСУ
# ==========================================
st.title("💧 RO-2022 Calculator — Розрахунок систем зворотного осмосу")
st.caption("Практичні №13–14 • Гуцалюк Маргарита, ХН-31 • Навчальна модель")
st.markdown("""
Вебдодаток для розрахунку технологічних параметрів та матеріального балансу одно- та двоступеневих систем 
зворотного осмосу з рециркуляцією на основі математичної моделі **RO-2022**.
""")

# ==========================================
# 4. БІЧНА ПАНЕЛЬ: ВХІДНІ ДАНІ
# ==========================================
st.sidebar.header("⚙️ Параметри розрахунку")

# Вибір режиму
mode = st.sidebar.radio(
    "Режим розрахунку системи:",
    ("Одноступеневий зворотний осмос (ЗО-1)", "Двоступеневий зворотний осмос (ЗО-2)")
)

st.sidebar.markdown("---")
st.sidebar.subheader("💧 Початкові параметри води та мембран")

Ci = st.sidebar.number_input("Початкова концентрація Ci (мг/л)", value=1000.0, min_value=0.0, step=10.0)
Gv = st.sidebar.number_input("Витрата суміші на вході Gv (м³/год)", value=100.0, min_value=0.1, step=5.0)
Xz = st.sidebar.number_input("Коефіцієнт селективності Xz (0..1)", value=0.99, min_value=0.0, max_value=1.0, step=0.001, format="%.4f")
Xp = st.sidebar.number_input("Коефіцієнт відбору пермеату Xp (0..1)", value=0.20, min_value=0.001, max_value=0.999, step=0.01)

st.sidebar.markdown("---")
st.sidebar.subheader("🔄 Параметри рециркуляції")

if mode == "Одноступеневий зворотний осмос (ЗО-1)":
    Xr = st.sidebar.number_input("Коефіцієнт рециклу Xr (0..1)", value=0.77, min_value=0.0, max_value=0.999, step=0.01)
else:
    Xr1 = st.sidebar.number_input("Коефіцієнт рециклу 1-го ступеня Xr1", value=0.20, min_value=0.0, max_value=0.999, step=0.01)
    Xr2 = st.sidebar.number_input("Коефіцієнт рециклу 2-го ступеня Xr2", value=0.25, min_value=0.0, max_value=0.999, step=0.000001, format="%.6f")

num_iterations = st.sidebar.slider("Кількість ітерацій розрахунку", min_value=10, max_value=500, value=100, step=10)

# ==========================================
# 5. ОБРОБКА ПОМИЛОК ТА ВАЛІДАЦІЯ
# ==========================================
error_found = False

if Xp >= 1.0 or Xp <= 0.0:
    st.error("❌ Помилка: Коефіцієнт відбору пермеату Xp повинен бути строго в межах від 0 до 1.")
    error_found = True

if mode == "Одноступеневий зворотний осмос (ЗО-1)" and (Xr >= 1.0 or Xr < 0.0):
    st.error("❌ Помилка: Коефіцієнт рециклу Xr повинен бути меншим за 1.0.")
    error_found = True

if mode == "Двоступеневий зворотний осмос (ЗО-2)" and (Xr1 >= 1.0 or Xr2 >= 1.0):
    st.error("❌ Помилка: Коефіцієнти рециклу Xr1 та Xr2 повинні бути меншими за 1.0.")
    error_found = True

if not error_found:
    # ==========================================
    # 6. АЛГОРИТМИ РОЗРАХУНКУ
    # ==========================================
    if mode == "Одноступеневий зворотний осмос (ЗО-1)":
        # Початкове наближення
        Cv = 1.2 * Ci
        
        history = []
        
        for i in range(1, num_iterations + 1):
            Gp, Cp, Gk, Ck = membrana(Gv, Cv, Xz, Xp)
            Gr, Gs = rozdiluvach(Gk, Xr)
            Gi, Cv = zmishyvach(Gr, Ck, Ci, Gv)
            
            history.append({
                "Ітерація": i,
                "Cv (мг/л)": Cv,
                "Cp (мг/л)": Cp,
                "Ck (мг/л)": Ck,
                "Gi (м³/год)": Gi,
                "Gk (м³/год)": Gk,
                "Gp (м³/год)": Gp,
                "Gr (м³/год)": Gr,
                "Gs (м³/год)": Gs
            })
        
        df_history = pd.DataFrame(history)
        
        # Перевірка матеріального балансу
        LP = Gi * Ci
        RP = Gp * Cp + Gs * Ck
        delta = abs(LP - RP)
        is_ok = delta <= 0.0001
        
        # ==========================================
        # 7. ВІДОБРАЖЕННЯ РЕЗУЛЬТАТІВ (ЗО-1)
        # ==========================================
        st.subheader("📊 Перевірка матеріального балансу LP–RP")
        st.write(f"Нев’язка балансу води: {Gi - Gp - Gs:.3e} м³/год.")
        
        col_b1, col_b2, col_b3, col_b4 = st.columns(4)
        col_b1.metric("Вхідний потік LP, г/год", f"{LP:.4f}")
        col_b2.metric("Вихідний потік RP, г/год", f"{RP:.4f}")
        col_b3.metric("Різниця |LP - RP|, г/год", f"{delta:.6f}")
        
        if is_ok:
            col_b4.success("BBB is OK (Баланс збігається)")
            st.success(f"✅ Перевірка матеріального балансу успішна! abs(LP - RP) = {delta:.6f} ≤ 0.0001 (BBB is OK).")
        else:
            col_b4.error("BBB is not OK")
            st.warning(f"⚠️ Відхилення матеріального балансу: abs(LP - RP) = {delta:.6f} > 0.0001 (BBB is not OK). Спробуйте збільшити кількість ітерацій.")

        tab1, tab2, tab3 = st.tabs(["📋 Зведена таблиця результатів", "📈 Графіки сходження та потоків", "📜 Таблиця ітерацій"])
        
        with tab1:
            st.subheader("Підсумкові технологічні параметри ЗО-1")
            res_summary = pd.DataFrame({
                "Параметр": [
                    "Витрата живильної води (Gi)",
                    "Витрата суміші на вході (Gv)",
                    "Витрата пермеату (Gp)",
                    "Витрата концентрату (Gk)",
                    "Витрата рециркуляції (Gr)",
                    "Витрата скиду (Gs)",
                    "Початкова концентрація (Ci)",
                    "Концентрація суміші на вході (Cv)",
                    "Концентрація пермеату (Cp)",
                    "Концентрація концентрату (Ck)"
                ],
                "Значення": [
                    f"{Gi:.4f} м³/год",
                    f"{Gv:.4f} м³/год",
                    f"{Gp:.4f} м³/год",
                    f"{Gk:.4f} м³/год",
                    f"{Gr:.4f} м³/год",
                    f"{Gs:.4f} м³/год",
                    f"{Ci:.4f} мг/л",
                    f"{Cv:.4f} мг/л",
                    f"{Cp:.4f} мг/л",
                    f"{Ck:.4f} мг/л"
                ]
            })
            st.table(res_summary)
            
        with tab2:
            st.subheader("Динаміка сходження концентрацій по ітераціях")
            fig_conc = px.line(
                df_history, 
                x="Ітерація", 
                y=["Cv (мг/л)", "Ck (мг/л)", "Cp (мг/л)"],
                title="Зміна концентрацій Cv, Ck, Cp у процесі ітерацій",
                labels={"value": "Концентрація (мг/л)", "variable": "Показник"}
            )
            st.plotly_chart(fig_conc, use_container_width=True)
            
            st.subheader("Співвідношення матеріальних потоків води")
            df_flows = pd.DataFrame({
                "Потік": ["Живильна вода (Gi)", "Пермеат (Gp)", "Рециркуляція (Gr)", "Скид (Gs)"],
                "Витрата (м³/год)": [Gi, Gp, Gr, Gs]
            })
            fig_flows = px.bar(
                df_flows,
                x="Потік",
                y="Витрата (м³/год)",
                color="Потік",
                text_auto=".2f",
                title="Розподіл витрат потоків у системі ЗО-1"
            )
            st.plotly_chart(fig_flows, use_container_width=True)

        with tab3:
            st.subheader("Повна історія розрахункових ітерацій")
            st.dataframe(df_history.style.format("{:.4f}", subset=df_history.columns[1:]), use_container_width=True)
            
            csv = df_history.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Завантажити дані ітерацій (CSV)",
                data=csv,
                file_name="ro1_iterations.csv",
                mime="text/csv"
            )

    else:
        # Двоступеневий зворотний осмос (ЗО-2)
        Cv1 = 1.1 * Ci
        
        history = []
        
        for i in range(1, num_iterations + 1):
            Gp1, Cp1, Gk1, Ck1 = membrana(Gv, Cv1, Xz, Xp)
            Gp2, Cp2, Gk2, Ck2 = membrana(Gp1, Cp1, Xz, Xp)
            Gr1, Gs1 = rozdiluvach(Gk1, Xr1)
            Gr2, Gs2 = rozdiluvach(Gk2, Xr2)
            Grr, Ckk = zmish2(Gr1, Ck1, Gr2, Ck2)
            Gii, Cv1 = zmishyvach(Grr, Ckk, Ci, Gv)
            
            history.append({
                "Ітерація": i,
                "Cv1 (мг/л)": Cv1,
                "Cp1 (мг/л)": Cp1,
                "Ck1 (мг/л)": Ck1,
                "Cp2 (мг/л)": Cp2,
                "Ck2 (мг/л)": Ck2,
                "Gii (м³/год)": Gii,
                "Gp1 (м³/год)": Gp1,
                "Gk1 (м³/год)": Gk1,
                "Gp2 (м³/год)": Gp2,
                "Gk2 (м³/год)": Gk2,
                "Grr (м³/год)": Grr,
                "Ckk (мг/л)": Ckk
            })
            
        df_history = pd.DataFrame(history)
        
        # Перевірка матеріального балансу ЗО-2
        LP = Gii * Ci
        RP = Gp2 * Cp2 + Gs1 * Ck1 + Gs2 * Ck2
        delta = abs(LP - RP)
        is_ok = delta <= 0.0001
        
        # ==========================================
        # 8. ВІДОБРАЖЕННЯ РЕЗУЛЬТАТІВ (ЗО-2)
        # ==========================================
        st.subheader("📊 Перевірка матеріального балансу LP–RP (ЗО-2)")
        # Додаткова умова з RO_2022.ipynb: Cv1 = Ci.
        st.write(f"Додаткова умова Cv1 = Ci: різниця {Cv1 - Ci:.6f} мг/л")
        k = (1 - Xp * (1 - Xz)) / (1 - Xp)
        denominator = Xp * (1 - Xp) * (1 - (1 - Xz) * k)
        if Ci > 0 and denominator > 0:
            target = Xr1 * (1 - Xp) * (k - 1) / denominator
            if 0 <= target < 1:
                st.info(f"Для Cv1 ≈ Ci у сталому режимі встановіть Xr2 ≈ {target:.6f}.")
            else:
                st.warning("За цих параметрів умова Cv1 = Ci не досягається допустимим Xr2.")
        st.write(f"Нев’язка балансу води: {Gii - Gp2 - Gs1 - Gs2:.3e} м³/год.")
        
        col_b1, col_b2, col_b3, col_b4 = st.columns(4)
        col_b1.metric("Вхідний потік LP, г/год", f"{LP:.4f}")
        col_b2.metric("Вихідний потік RP, г/год", f"{RP:.4f}")
        col_b3.metric("Різниця |LP - RP|, г/год", f"{delta:.6f}")
        
        if is_ok:
            col_b4.success("BBB is OK (Баланс збігається)")
            st.success(f"✅ Перевірка матеріального балансу успішна! abs(LP - RP) = {delta:.6f} ≤ 0.0001 (BBB is OK).")
        else:
            col_b4.error("BBB is not OK")
            st.warning(f"⚠️ Відхилення матеріального балансу: abs(LP - RP) = {delta:.6f} > 0.0001 (BBB is not OK). Спробуйте скоригувати коефіцієнти рециклу або кількість ітерацій.")

        tab1, tab2, tab3 = st.tabs(["📋 Зведена таблиця результатів", "📈 Графіки сходження та порівняння", "📜 Таблиця ітерацій"])
        
        with tab1:
            st.subheader("Підсумкові технологічні параметри двоступеневої системи")
            res_summary = pd.DataFrame({
                "Параметр": [
                    "Витрата підживлення (Gii)",
                    "Вхідна витрата 1-го ступеня (Gv)",
                    "Пермеат 1-го ступеня (Gp1)",
                    "Концентрат 1-го ступеня (Gk1)",
                    "Рецикл 1-го ступеня (Gr1)",
                    "Скид 1-го ступеня (Gs1)",
                    "Пермеат 2-го ступеня (Gp2)",
                    "Концентрат 2-го ступеня (Gk2)",
                    "Рецикл 2-го ступеня (Gr2)",
                    "Скид 2-го ступеня (Gs2)",
                    "Сумарний рецикл (Grr)",
                    "Концентрація суміші на вході 1-го ступеня (Cv1)",
                    "Концентрація пермеату 1-го ступеня (Cp1)",
                    "Концентрація концентрату 1-го ступеня (Ck1)",
                    "Концентрація пермеату 2-го ступеня (Cp2)",
                    "Концентрація концентрату 2-го ступеня (Ck2)",
                    "Концентрація сумарного рециклу (Ckk)"
                ],
                "Значення": [
                    f"{Gii:.4f} м³/год",
                    f"{Gv:.4f} м³/год",
                    f"{Gp1:.4f} м³/год",
                    f"{Gk1:.4f} м³/год",
                    f"{Gr1:.4f} м³/год",
                    f"{Gs1:.4f} м³/год",
                    f"{Gp2:.4f} м³/год",
                    f"{Gk2:.4f} м³/год",
                    f"{Gr2:.4f} м³/год",
                    f"{Gs2:.4f} м³/год",
                    f"{Grr:.4f} м³/год",
                    f"{Cv1:.4f} мг/л",
                    f"{Cp1:.4f} мг/л",
                    f"{Ck1:.4f} мг/л",
                    f"{Cp2:.4f} мг/л",
                    f"{Ck2:.4f} мг/л",
                    f"{Ckk:.4f} мг/л"
                ]
            })
            st.table(res_summary)

        with tab2:
            st.subheader("Динаміка сходження концентрацій на ступенях")
            fig_conc2 = px.line(
                df_history, 
                x="Ітерація", 
                y=["Cv1 (мг/л)", "Ck1 (мг/л)", "Cp1 (мг/л)", "Ck2 (мг/л)", "Cp2 (мг/л)"],
                title="Зміна концентрацій на 1-му та 2-му ступенях",
                labels={"value": "Концентрація (мг/л)", "variable": "Показник"}
            )
            st.plotly_chart(fig_conc2, use_container_width=True)
            
            st.subheader("Порівняння пермеату та скидів")
            df_comp = pd.DataFrame({
                "Категорія потоку": ["Пермеат 1-го ст. (Gp1)", "Пермеат 2-го ст. (Gp2)", "Скид 1-го ст. (Gs1)", "Скид 2-го ст. (Gs2)"],
                "Витрата (м³/год)": [Gp1, Gp2, Gs1, Gs2]
            })
            fig_comp = px.bar(
                df_comp,
                x="Категорія потоку",
                y="Витрата (м³/год)",
                color="Категорія потоку",
                text_auto=".2f",
                title="Порівняльний аналіз вихідних потоків ЗО-2"
            )
            st.plotly_chart(fig_comp, use_container_width=True)

        with tab3:
            st.subheader("Повна історія розрахункових ітерацій ЗО-2")
            st.dataframe(df_history.style.format("{:.4f}", subset=df_history.columns[1:]), use_container_width=True)
            
            csv = df_history.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Завантажити дані ітерацій (CSV)",
                data=csv,
                file_name="ro2_iterations.csv",
                mime="text/csv"
            )
