import streamlit as st
import akshare as ak
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
from datetime import datetime, timedelta

# --- 页面配置 ---
st.set_page_config(page_title="A股智能分析助手", layout="wide")
st.title("📈 A股智能分析与预测系统")

# --- 1. 获取数据函数 ---
@st.cache_data(ttl=3600) # 缓存数据，避免频繁请求
def get_stock_data(symbol, period="daily"):
    # 这里以 akshare 获取东财数据为例
    # symbol 需要是 6 位代码，如 "600519"
    try:
        start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
        end_date = datetime.now().strftime("%Y%m%d")
        
        # 获取日线数据
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start_date, end_date=end_date, adjust="qfq")
        df.rename(columns={'日期':'Date', '开盘':'Open', '收盘':'Close', '最高':'High', '最低':'Low', '成交量':'Volume'}, inplace=True)
        df['Date'] = pd.to_datetime(df['Date'])
        df.set_index('Date', inplace=True)
        return df
    except Exception as e:
        return None

# --- 2. 买卖点分析逻辑 ---
def analyze_signal(df):
    # 计算 MACD
    macd = df.ta.macd(fast=12, slow=26, signal=9)
    df = pd.concat([df, macd], axis=1)
    
    # 计算 RSI
    df['RSI'] = df.ta.rsi(length=14)
    
    # 获取最新一天数据
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    signals = []
    
    # MACD 金叉策略 (简单的买入信号)
    if prev['MACDh_12_26_9'] < 0 and latest['MACDh_12_26_9'] > 0:
        signals.append("🔥 **买入信号**: MACD底背离金叉，趋势可能转强。")
    elif prev['MACDh_12_26_9'] > 0 and latest['MACDh_12_26_9'] < 0:
        signals.append("⚠️ **卖出信号**: MACD死叉，建议规避风险。")
        
    # RSI 超买超卖
    if latest['RSI'] > 70:
        signals.append("⚠️ **风险提示**: RSI超买(>70)，注意回调风险。")
    elif latest['RSI'] < 30:
        signals.append("💡 **机会提示**: RSI超卖(<30)，可能有反弹机会。")
        
    # 均线策略
    df['MA20'] = df.ta.sma(length=20)
    if latest['Close'] > latest['MA20']:
        signals.append("✅ **趋势**: 股价站上20日均线，处于多头趋势。")
    else:
        signals.append("🛑 **趋势**: 股价跌破20日均线，处于空头趋势。")
        
    return signals, df

# --- 3. 每日推荐策略 (模拟) ---
# 真实的选股需要遍历几千只股票，速度较慢，这里用简单的逻辑演示
def get_daily_recommendations():
    st.info("正在扫描市场势头向上的股票 (模拟数据，实际需遍历全市场)...")
    # 这里通常会连接数据库，查询符合条件的股票
    # 策略示例：昨日涨幅 > 3% 且 量比 > 1.5 且 站上5日线
    
    # 为了演示，直接返回几个热门股
    recommendations = [
        {"代码": "600519", "名称": "贵州茅台", "推荐理由": "白酒龙头，防御性强"},
        {"代码": "300750", "名称": "宁德时代", "推荐理由": "锂电板块资金回流"},
        {"代码": "002594", "名称": "比亚迪", "推荐理由": "销量超预期，均线多头排列"}
    ]
    return pd.DataFrame(recommendations)

# --- 界面布局 ---

# 侧边栏：每日推荐
with st.sidebar:
    st.header("🌅 每日精选 (9:00前更新)")
    if st.button("获取今日推荐"):
        rec_df = get_daily_recommendations()
        st.table(rec_df)
    st.markdown("---")
    st.markdown("**操作说明**：输入股票代码（如 000001），点击分析。")

# 主界面：个股分析
col1, col2 = st.columns([3, 1])
with col1:
    stock_code = st.text_input("请输入股票代码 (6位数字)", value="600519")

if st.button("开始分析") or stock_code:
    with st.spinner('正在拉取数据并计算...'):
        df = get_stock_data(stock_code)
        
        if df is not None:
            signals, df_analyzed = analyze_signal(df)
            
            # 1. 显示当前价格信息
            last_close = df_analyzed.iloc[-1]['Close']
            change = (df_analyzed.iloc[-1]['Close'] - df_analyzed.iloc[-2]['Close']) / df_analyzed.iloc[-2]['Close'] * 100
            st.metric(label="最新收盘价", value=f"{last_close:.2f}", delta=f"{change:.2f}%")
            
            # 2. 智能分析结论
            st.subheader("🤖 AI 智能买卖分析")
            if not signals:
                st.write("当前无明显技术指标信号，建议观望。")
            else:
                for s in signals:
                    st.write(s)
            
            # 3. K线图展示
            st.subheader("📊 技术走势图 (含MA20)")
            fig = go.Figure(data=[go.Candlestick(x=df.index,
                            open=df['Open'], high=df['High'],
                            low=df['Low'], close=df['Close'], name='K线'),
                            go.Scatter(x=df.index, y=df['MA20'], line=dict(color='orange', width=1), name='MA20')
                            ])
            fig.update_layout(height=500, xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)
            
            # 4. 简单预测 (支撑位/压力位)
            st.subheader("🔮 今日走势预测参考")
            # 使用简单的 Pivot Point 算法预测今日支撑压力
            high = df.iloc[-1]['High']
            low = df.iloc[-1]['Low']
            close = df.iloc[-1]['Close']
            pivot = (high + low + close) / 3
            r1 = 2 * pivot - low
            s1 = 2 * pivot - high
            
            col_p1, col_p2, col_p3 = st.columns(3)
            col_p1.metric("第一压力位 (R1)", f"{r1:.2f}")
            col_p2.metric("中枢价 (Pivot)", f"{pivot:.2f}")
            col_p3.metric("第一支撑位 (S1)", f"{s1:.2f}")
            st.caption("注：若开盘价在枢轴点上方，今日偏多头；反之偏空头。")
            
        else:
            st.error("无法获取数据，请检查代码是否正确或网络连接。")
