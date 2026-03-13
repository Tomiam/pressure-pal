import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime

# --- CONFIG ---
# Replace the string below with your actual API Key
API_KEY = "94e26a1f8cfc71115ec1d8bea3ec4fcb" 

st.set_page_config(page_title="Pressure Pal", page_icon="🌤️", layout="wide")

# Custom Styling
# Custom Styling to fix the "White on White" text issue
# Custom Styling to match the Search Box theme
st.markdown("""
    <style>
    /* This targets the metric card and matches the search box background */
    [data-testid="stMetric"] {
        background-color: rgba(151, 166, 195, 0.15); /* Match standard input gray */
        padding: 15px;
        border-radius: 0.5rem;
        border: 1px solid rgba(49, 51, 63, 0.2);
    }
    
    /* Ensures text adapts to theme (Light/Dark) */
    [data-testid="stMetricLabel"] {
        color: inherit !important;
    }
    [data-testid="stMetricValue"] {
        color: inherit !important;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)

# Default set to Southampton
city_input = st.text_input("Search for a city:", "Southampton, UK")

def get_data(city):
    url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={API_KEY}&units=metric"
    res = requests.get(url).json()
    return res

if city_input:
    data = get_data(city_input)
    
    if data.get("cod") == "200":
        # 1. Process Data
        df = pd.DataFrame([
            {
                "DateTime": datetime.fromtimestamp(f['dt']),
                "Pressure": f['main']['pressure'],
            } for f in data['list']
        ])

        # 2. Gradient Logic (6-hour drop detection)
        # Shift -2 looks at the data point 6 hours ahead (since readings are every 3 hours)
        df['diff_6h'] = df['Pressure'].shift(-2) - df['Pressure']
        high_risk_times = df[df['diff_6h'] <= -3]

        # --- TABS ---
        tab1, tab2 = st.tabs(["🚨 Current Risk", "📅 5-Day Planning"])

        with tab1:
            current_p = df.iloc[0]['Pressure']
            current_diff = df.iloc[0]['diff_6h']
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Current Pressure", f"{current_p} hPa")
            with col2:
                if current_diff <= -3:
                    st.error(f"### ALERT: Rapid Drop!\nExpect a {abs(round(current_diff, 1))} hPa fall soon.")
                elif current_p < 1003:
                    st.warning("### CAUTION: Low Pressure Zone\nYou are currently in the risk zone (< 1003 hPa).")
                else:
                    st.success("### Status: Stable\nNo immediate triggers detected.")
            
            # 24hr Detailed Chart
            st.subheader("Next 24 Hours")
            df_24h = df.head(8).copy()
            fig_24 = px.line(df_24h, x="DateTime", y="Pressure", markers=True)
            
            # Red Shaded Zone (< 1003 hPa)
            fig_24.add_hrect(
                y0=min(df_24h['Pressure'].min() - 2, 995), 
                y1=1003, 
                fillcolor="red", 
                opacity=0.15, 
                line_width=0,
                annotation_text="High Risk Zone",
                annotation_position="bottom left"
            )
            
            fig_24.update_traces(line_color='#FF4B4B', marker=dict(size=8))
            fig_24.update_layout(yaxis_title="hPa", hovermode="x unified")
            st.plotly_chart(fig_24, use_container_width=True)

        with tab2:
            st.subheader("5-Day Barometric Trend")
            
            fig_5d = px.line(df, x="DateTime", y="Pressure", title="Pressure Movement & Risk Zones")
            
            # Red Shaded Zone (< 1003 hPa)
            fig_5d.add_hrect(
                y0=min(df['Pressure'].min() - 2, 990), 
                y1=1003, 
                fillcolor="red", 
                opacity=0.15, 
                line_width=0, 
                annotation_text="High Risk Zone (< 1003hPa)", 
                annotation_position="bottom left"
            )
            
            # Add High Gradient markers (The Red X's)
            fig_5d.add_scatter(
                x=high_risk_times['DateTime'], 
                y=high_risk_times['Pressure'], 
                mode='markers', 
                name='Rapid Drop Trigger', 
                marker=dict(color='red', size=12, symbol='x')
            )
            
            st.plotly_chart(fig_5d, use_container_width=True)
            
            if not high_risk_times.empty:
                st.write("### ⚠️ Predicted Rapid Drops")
                risk_display = high_risk_times[['DateTime', 'Pressure', 'diff_6h']].copy()
                risk_display.columns = ['Start Time', 'Starting Pressure', 'Drop Amount (6h)']
                st.table(risk_display.head(5))

    else:
        st.error(f"Error: {data.get('message', 'City not found')}")