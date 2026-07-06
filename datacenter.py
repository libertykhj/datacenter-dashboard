import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# ══════════════════════════════════════
# 데이터 로드 및 정제
# ══════════════════════════════════════
@st.cache_data
def load_data():
    df = pd.read_csv('data_center_hybrid.csv')
    df = df.dropna(subset=['Estimated_Capacity_MW', 'PUE', 'WUE_L_per_kWh',
                            'Daily_Electricity_Usage_MWh', 'Daily_Water_Usage_Gallons'])
    df['Daily_Water_Usage_L'] = df['Daily_Water_Usage_Gallons'] * 3.78541
    kr = df[df['Country'].str.contains('Korea', case=False, na=False)].copy()
    return df, kr

df, kr = load_data()
kr_2025 = kr[kr['Year'] == 2025]
g25 = df[df['Year'] == 2025]

yearly = kr.groupby('Year').agg(
    총전력_MWh=('Daily_Electricity_Usage_MWh', 'sum'),
    총용수_L=('Daily_Water_Usage_L', 'sum'),
    PUE_중앙값=('PUE', 'median'),
    WUE_중앙값=('WUE_L_per_kWh', 'median')
).round(2)
yearly['총용수_톤'] = (yearly['총용수_L'] / 1000).round(0)

cagr_elec = (yearly['총전력_MWh'].iloc[-1] / yearly['총전력_MWh'].iloc[0]) ** (1/6) - 1
cagr_water = (yearly['총용수_톤'].iloc[-1] / yearly['총용수_톤'].iloc[0]) ** (1/6) - 1

policy = {2026: 0.8, 2027: 2.4, 2028: 5.0, 2029: 8.4,
          2030: 10.1, 2031: 11.7, 2032: 13.4, 2033: 15.1, 2034: 16.7, 2035: 18.4}

# 전망 계산용 "AI 하이퍼스케일 평균" — 여러 냉각방식이 섞인 시나리오 대표값 (전망 그래프 전용)
hs = df[(df['Year'] == 2025) & (df['Facility_Type'] == 'Hyperscale/AI')]
hs_pue, hs_wue = hs['PUE'].median(), hs['WUE_L_per_kWh'].median()
util = 0.77

base_elec, base_water = yearly['총전력_MWh'].iloc[-1], yearly['총용수_톤'].iloc[-1]
proj_years, proj_elec, proj_water = [], [], []
for i, (year, gw) in enumerate(policy.items(), start=1):
    be = base_elec * (1 + cagr_elec) ** i
    bw = base_water * (1 + cagr_water) ** i
    it_kwh = gw * 1000 * 1000 * 24 * util
    proj_years.append(year)
    proj_elec.append(be + it_kwh * hs_pue / 1000)
    proj_water.append(bw + it_kwh * hs_wue / 1000)

# ══════════════════════════════════════
# ① 처음 웹페이지 설명
# ══════════════════════════════════════
st.set_page_config(page_title="AI 데이터센터 임팩트 리포트", layout="wide")
st.title("🏢 18.4GW — AI 데이터센터 전력·용수 임팩트 리포트")
st.markdown(
    "550조 원이 만들 대한민국 AI 데이터센터. 그만큼의 전기와 물은, 데이터로 계산했습니다.\n\n"
    "글로벌 데이터센터 126,770개 관측치 · 2019–2025 패널 데이터 분석 기반"
)
st.divider()

# ══════════════════════════════════════
# ② 두 단계로 짓는 18.4GW (정책 로드맵)
# ══════════════════════════════════════
st.header("🎯 두 단계로 짓는 18.4GW")
st.write("정부는 수도권 집중에서 벗어나 전국에 분산 건설하는 방식으로, 2단계에 걸쳐 AI 데이터센터를 조성할 계획입니다.")

c1, c2, c3 = st.columns(3)
with c1:
    st.info("**1단계 · ~2029년**\n\n### 8.4 GW\n550조 원 규모 투자 (SK·GS·네이버)")
with c2:
    st.info("**2단계 · ~2035년**\n\n### +10 GW\n6년간 추가 구축")
with c3:
    st.success("**최종 목표 · 2035년**\n\n### 18.4 GW\n현재 국내 총량(약 1.6GW)의 약 11배")
st.divider()

# ══════════════════════════════════════
# ③ 국내 데이터센터 일일 전력 사용량
# ══════════════════════════════════════
st.header("📈 국내 데이터센터 일일 전력 사용량")
st.caption("파란 실선 = 실측(2019–2025) · 주황 점선 = 로드맵 기반 전망(2026–2035)")

fig_elec = go.Figure()
fig_elec.add_trace(go.Scatter(x=yearly.index, y=yearly['총전력_MWh'],
    mode='lines+markers', name='실측', line=dict(color='#0071e3', width=3)))
fig_elec.add_trace(go.Scatter(x=[2025] + proj_years, y=[base_elec] + proj_elec,
    mode='lines+markers', name='전망', line=dict(color='#ff9500', width=3, dash='dash')))
fig_elec.update_layout(xaxis_title="연도", yaxis_title="MWh/일", height=420)
st.plotly_chart(fig_elec, use_container_width=True)

elec_2035_twh = proj_elec[-1] * 365 / 1_000_000
st.info(f"📈 2035년 일일 전력 사용량은 약 **{proj_elec[-1]:,.0f} MWh** — "
        f"2025년({base_elec:,.0f} MWh)의 **{proj_elec[-1]/base_elec:.1f}배**. "
        f"연간으로 환산하면 약 **{elec_2035_twh:.0f}TWh**로, "
        f"국내 연간 전력소비량(약 570TWh)의 **{elec_2035_twh/570*100:.0f}%** 수준에 이릅니다.")
st.divider()

# ══════════════════════════════════════
# ④ 국내 데이터센터 일일 용수 사용량
# ══════════════════════════════════════
st.header("💧 국내 데이터센터 일일 용수 사용량")
st.caption("청록 실선 = 실측(2019–2025) · 주황 점선 = 로드맵 기반 전망(2026–2035)")

fig_water = go.Figure()
fig_water.add_trace(go.Scatter(x=yearly.index, y=yearly['총용수_톤'],
    mode='lines+markers', name='실측', line=dict(color='#30b0c7', width=3)))
fig_water.add_trace(go.Scatter(x=[2025] + proj_years, y=[base_water] + proj_water,
    mode='lines+markers', name='전망', line=dict(color='#ff9500', width=3, dash='dash')))
fig_water.update_layout(xaxis_title="연도", yaxis_title="톤/일", height=420)
st.plotly_chart(fig_water, use_container_width=True)

st.info(f"💧 2035년 일일 용수 수요는 약 **{proj_water[-1]:,.0f}톤** — "
        f"2025년({base_water:,.0f}톤)의 **{proj_water[-1]/base_water:.0f}배**. "
        f"전력(약 {proj_elec[-1]/base_elec:.0f}배)보다 용수가 더 가파른 이유는, "
        f"AI 하이퍼스케일 시설의 WUE({hs_wue:.2f} L/kWh)가 "
        f"기존 국내 시설 중앙값({yearly['WUE_중앙값'].iloc[-1]:.2f})보다 훨씬 높기 때문입니다.")
st.divider()

# ══════════════════════════════════════
# ⑤ 전력 효율(PUE) 개선 추세 — 한국 vs 글로벌
# ══════════════════════════════════════
st.header("⚡ 전력 효율(PUE) 개선 추세 — 한국 vs 글로벌")
st.caption("PUE가 1에 가까울수록 IT 장비 외 손실이 적다는 의미 · 연도별 중앙값")

global_yearly_pue = df.groupby('Year')['PUE'].median()
fig_pue = go.Figure()
fig_pue.add_trace(go.Scatter(x=yearly.index, y=yearly['PUE_중앙값'],
    mode='lines+markers', name='한국', line=dict(color='#0071e3', width=3)))
fig_pue.add_trace(go.Scatter(x=global_yearly_pue.index, y=global_yearly_pue.values,
    mode='lines+markers', name='글로벌', line=dict(color='#a1a1a6', width=2, dash='dot')))
fig_pue.update_layout(xaxis_title="연도", yaxis_title="PUE (중앙값)", height=420)
st.plotly_chart(fig_pue, use_container_width=True)

gap = yearly['PUE_중앙값'].iloc[-1] - global_yearly_pue.iloc[-1]
st.info(f"⚡ 한국의 PUE 중앙값은 {yearly['PUE_중앙값'].iloc[0]:.2f} → {yearly['PUE_중앙값'].iloc[-1]:.2f}로 "
        f"꾸준히 개선됐지만, 글로벌 중앙값보다 **약 {gap:.2f}p 높게(비효율)** 유지되고 있습니다.")
st.divider()

# ══════════════════════════════════════
# ⑥ 설비용량 → 전력 사용량 회귀분석
# ══════════════════════════════════════
st.header("📐 설비용량 → 전력 사용량 회귀분석")
st.caption("2025년 글로벌 시설, 로그-로그 스케일")

x = np.log10(g25['Estimated_Capacity_MW'])
y = np.log10(g25['Daily_Electricity_Usage_MWh'])
slope, intercept = np.polyfit(x, y, 1)
r2 = np.corrcoef(x, y)[0, 1] ** 2

fig_scatter = go.Figure()
fig_scatter.add_trace(go.Scatter(x=g25['Estimated_Capacity_MW'], y=g25['Daily_Electricity_Usage_MWh'],
    mode='markers', name='글로벌', marker=dict(color='#a1a1a6', size=5, opacity=0.4)))
fig_scatter.add_trace(go.Scatter(x=kr_2025['Estimated_Capacity_MW'], y=kr_2025['Daily_Electricity_Usage_MWh'],
    mode='markers', name='한국', marker=dict(color='#0071e3', size=8)))
fig_scatter.update_layout(xaxis_type="log", yaxis_type="log",
    xaxis_title="설비용량 (MW, 로그)", yaxis_title="일일 전력 (MWh, 로그)", height=460)
st.plotly_chart(fig_scatter, use_container_width=True)

st.info(f"📐 회귀식: log(전력) = {slope:.3f} × log(용량) + {intercept:.3f}  |  **R² = {r2:.2f}**\n\n"
        f"설비용량 하나만으로 일일 전력 사용량 분산의 **{r2*100:.0f}%가 설명**됩니다. "
        f"기울기 {slope:.3f}(<1)는 규모가 커질수록 MW당 전력이 소폭 절감되는 **규모의 효율**을 시사합니다.")
st.divider()

# ══════════════════════════════════════
# ⑦ 냉각 방식별 물 사용 효율(WUE)
# ══════════════════════════════════════
st.header("🚰 냉각 방식별 물 사용 효율(WUE)")
st.caption("2025년 글로벌 중앙값 · L/kWh(IT) · 낮을수록 물을 적게 사용")

cooling_stats = g25.groupby('Cooling_System_Type').agg(
    PUE=('PUE', 'median'), WUE=('WUE_L_per_kWh', 'median')
).round(3)

fig_cool = go.Figure(go.Bar(x=cooling_stats.index, y=cooling_stats['WUE'],
    marker_color=['#34c759', '#0071e3', '#ff9500']))
fig_cool.update_layout(yaxis_title="WUE (L/kWh)", height=380)
st.plotly_chart(fig_cool, use_container_width=True)

if 'Evaporative' in cooling_stats.index and 'Air Cooled' in cooling_stats.index:
    evap = cooling_stats.loc['Evaporative', 'WUE']
    air = cooling_stats.loc['Air Cooled', 'WUE']
    st.info(f"🚰 증발식 냉각({evap:.2f} L/kWh)은 공랭식({air:.2f})의 **약 {evap/air:.0f}배** 물을 씁니다. "
            f"같은 GW라도 **냉각 방식 선택에 따라 용수 수요가 크게 갈립니다** — 아래 시뮬레이터에서 확인해 보세요.")
st.divider()

# ══════════════════════════════════════
# ⑧ 전력·용수 수요 시뮬레이터 (냉각 방식 = 전기·물 동시 결정)
# ══════════════════════════════════════
st.header("🎛️ 전력·용수 수요 시뮬레이터")
st.caption("기준: IT 부하율 77% · 전력 = IT부하 × PUE · 용수 = IT부하 × WUE")
st.caption("냉각 방식 하나를 고르면, 그 방식의 실측 전력·물 효율이 함께 적용됩니다 (PUE와 WUE는 같은 시설에서 나온 짝입니다)")

cool_name_map = {'Air Cooled': '공랭식', 'Evaporative': '증발식', 'Liquid Cooled': '액침·수랭식'}
cool_order = ['Liquid Cooled', 'Air Cooled', 'Evaporative']  # 효율 좋은 순 → 나쁜 순

options = [f"{cool_name_map[c]} (PUE {cooling_stats.loc[c,'PUE']:.2f} · WUE {cooling_stats.loc[c,'WUE']:.2f})"
           for c in cool_order]

sc1, sc2 = st.columns([2, 1])
with sc1:
    gw_input = st.slider("신규 AI 데이터센터 설비용량 (GW)", 0.5, 18.4, 8.4, 0.1)
    st.caption("현재 국내 총량 1.6 · 2029 목표 8.4 · 2035 목표 18.4")
with sc2:
    choice = st.selectbox("냉각 방식 선택", options)

sel_cool_en = cool_order[options.index(choice)]
sel_pue = cooling_stats.loc[sel_cool_en, 'PUE']
sel_wue = cooling_stats.loc[sel_cool_en, 'WUE']

it_kwh_sim = gw_input * 1e6 * 24 * util
elec_gwh = it_kwh_sim * sel_pue / 1e6
elec_twh_yr = elec_gwh * 365 / 1000
water_ton = it_kwh_sim * sel_wue / 1000
homes = elec_gwh * 1e6 / 11.5
ppl = water_ton * 1000 / 300

o1, o2, o3 = st.columns(3)
with o1:
    st.metric("일일 전력 사용량", f"{elec_gwh:,.1f} GWh")
    st.caption(f"연간 {elec_twh_yr:.1f} TWh · 국내 소비량의 {elec_twh_yr/570*100:.1f}%")
with o2:
    st.metric("일일 용수 사용량", f"{water_ton:,.0f} 톤")
    st.caption(f"국민 약 {ppl/10000:.0f}만 명의 하루치 물 사용량")
with o3:
    st.metric("가구 전력 환산", f"{homes:,.0f} 가구")
    st.caption("4인 가구 하루 사용량(약 11.5kWh) 기준")

st.markdown("**세 방식을 같은 용량으로 지었을 때 비교**")
comp_rows = []
for c in cool_order:
    p, w = cooling_stats.loc[c, 'PUE'], cooling_stats.loc[c, 'WUE']
    comp_rows.append({
        "냉각 방식": cool_name_map[c], "PUE": p, "WUE": w,
        "일일 전력(GWh)": round(it_kwh_sim * p / 1e6, 1),
        "일일 용수(톤)": round(it_kwh_sim * w / 1000, 0),
    })
comp_df = pd.DataFrame(comp_rows).set_index("냉각 방식")
st.dataframe(comp_df, use_container_width=True)

best_water, worst_water = comp_df["일일 용수(톤)"].min(), comp_df["일일 용수(톤)"].max()
best_elec, worst_elec = comp_df["일일 전력(GWh)"].min(), comp_df["일일 전력(GWh)"].max()

st.info(
    f"💡 같은 {gw_input:.1f}GW라도 냉각 방식에 따라 "
    f"전력은 **{best_elec:,.0f}~{worst_elec:,.0f} GWh**, "
    f"용수는 **{best_water:,.0f}~{worst_water:,.0f}톤**까지 갈립니다. "
    f"**액침·수랭식이 전력·물 모두 가장 적게 쓰는 방식**입니다."
)
st.divider()

# ══════════════════════════════════════
# ⑨ 데이터가 말하는 세 가지 (결론) — 선택→절감 프레임
# ══════════════════════════════════════
st.header("🔎 데이터가 말하는 세 가지 — 선택이 만드는 차이")
st.caption("18.4GW 완공 시점(2035년) 기준, 설계 선택에 따른 전력·용수 수요 차이를 계산했습니다.")

full_gw = 18.4
it_kwh_full = full_gw * 1e6 * 24 * util

liquid = cooling_stats.loc['Liquid Cooled']
evapo = cooling_stats.loc['Evaporative']
domestic_pue_val = yearly['PUE_중앙값'].iloc[-1]

worst = {"elec": it_kwh_full * domestic_pue_val / 1e6, "water": it_kwh_full * evapo['WUE'] / 1000}
plan  = {"elec": it_kwh_full * hs_pue / 1e6,            "water": it_kwh_full * hs_wue / 1000}
best  = {"elec": it_kwh_full * hs_pue / 1e6,            "water": it_kwh_full * liquid['WUE'] / 1000}

elec_saving_pct = (worst["elec"] - plan["elec"]) / worst["elec"] * 100
water_saving_pct = (plan["water"] - best["water"]) / plan["water"] * 100
elec_saving_twh_yr = (worst["elec"] - plan["elec"]) * 365 / 1000
water_saving_ton_yr = (plan["water"] - best["water"]) * 365

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    x=["비효율 설계\n(국내평균 PUE)", "현재 계획\n(AI 최적 PUE)", "최적 설계\n(AI 최적 PUE)"],
    y=[worst["elec"], plan["elec"], best["elec"]],
    marker_color=['#ff453a', '#ff9500', '#34c759'],
    text=[f'{v:,.0f}' for v in [worst["elec"], plan["elec"], best["elec"]]], textposition='outside'
))
fig_compare.update_layout(title="설계 선택에 따른 18.4GW 일일 전력 수요 비교", yaxis_title="GWh/일", height=380)
st.plotly_chart(fig_compare, use_container_width=True)

fig_compare_w = go.Figure()
fig_compare_w.add_trace(go.Bar(
    x=["현재 계획\n(증발식 등 혼합)", "최적 설계\n(액침·수랭)"],
    y=[plan["water"], best["water"]],
    marker_color=['#ff9500', '#34c759'],
    text=[f'{v:,.0f}' for v in [plan["water"], best["water"]]], textposition='outside'
))
fig_compare_w.update_layout(title="냉각 방식에 따른 18.4GW 일일 용수 수요 비교", yaxis_title="톤/일", height=380)
st.plotly_chart(fig_compare_w, use_container_width=True)

st.divider()

r1, r2c, r3 = st.columns(3)
with r1:
    st.markdown(f"### 01. PUE 선택 하나로 전력 **{elec_saving_pct:.0f}%** 절감")
    st.write(
        f"18.4GW를 국내 평균 효율(PUE {domestic_pue_val:.2f})로 지으면 일일 **{worst['elec']:,.0f}GWh**, "
        f"AI 하이퍼스케일 수준(PUE {hs_pue:.2f})으로 지으면 일일 **{plan['elec']:,.0f}GWh**가 필요합니다.\n\n"
        f"→ 설계 기준 하나만 바꿔도 연간 **{elec_saving_twh_yr:,.0f}TWh**가 절약됩니다."
    )
with r2c:
    st.markdown(f"### 02. 냉각 방식 선택으로 용수 **{water_saving_pct:.0f}%** 절감")
    st.write(
        f"같은 PUE(하이퍼스케일 기준)라도, 증발식 계열 대신 액침·수랭식을 채택하면 "
        f"일일 용수가 **{plan['water']:,.0f}톤 → {best['water']:,.0f}톤**으로 줄어듭니다.\n\n"
        f"→ 냉각 방식 결정 하나로 연간 **{water_saving_ton_yr:,.0f}톤**의 물을 절약할 수 있습니다."
    )
with r3:
    st.markdown(f"### 03. 최적 설계 조합 시 전력 {elec_saving_pct:.0f}% · 용수 {water_saving_pct:.0f}% 동시 절감")
    st.write(
        f"'비효율 설계'와 '최적 설계'를 비교하면, "
        f"전력은 연간 **{elec_saving_twh_yr:,.0f}TWh**, 용수는 연간 **{water_saving_ton_yr:,.0f}톤** 차이가 납니다.\n\n"
        f"→ 이는 국내 연간 전력소비량의 **{elec_saving_twh_yr/570*100:.1f}%**에 해당하는 규모로, "
        f"**설계 단계 의사결정만으로 확보 가능한** 자원입니다."
    )

with st.expander("📎 데이터 출처 및 가정 보기"):
    st.markdown(f"""
    - **분석 데이터**: 글로벌 데이터센터 하이브리드 패널 데이터셋 ({len(df):,}개 시설×연도 관측치, 2019–2025)
    - **정책 수치**: 정부 AI 데이터센터 투자 계획 (2029년까지 8.4GW·550조 원, 2035년까지 총 18.4GW)
    - **전망 가정**: 기존 시설은 실측 CAGR(전력 {cagr_elec*100:.1f}%·용수 {cagr_water*100:.1f}%)로 성장, "
      신규 정책 용량은 하이퍼스케일 원단위(PUE {hs_pue:.2f}, WUE {hs_wue:.2f}, 가동률 77%) 적용
    - **시뮬레이터**: 냉각 방식별 PUE·WUE는 같은 시설 그룹에서 함께 집계한 실측 짝(2025년 글로벌 중앙값)
    - **비교 기준**: 국내 연간 전력소비량 약 570TWh, 1인 일일 물 사용량 약 300L, 4인 가구 일일 전력 약 11.5kWh
    - 전망치는 데이터 기반 시나리오 추정이며, 실제 수요는 기술 발전·정책·입지에 따라 달라질 수 있습니다.
    """)
