import calendar
import datetime
import html  #! 新增：安全輸出月曆活動名稱
import uuid
from datetime import date
import streamlit as st
import sxtwl  # 用於農曆與天干地支計算

# 設定網頁標題與排版
st.set_page_config(
    page_title="龍天宮萬年曆與法會服務",
    page_icon="🏮",
    layout="wide",
)

st.markdown(
    """
    <style>
    button[data-testid="stExpandSidebarButton"] {
      width: auto !important;
      min-width: max-content !important;
      padding: 0 0.4rem !important;
    }
    button[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {
      display: none !important;
    }
    button[data-testid="stExpandSidebarButton"]::after {
      content: "請點開";
      /* # * 改為紅字 */
      color: #c00;
      font-size: 0.75rem;
      white-space: nowrap;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- 龍天宮年度固定/丁未年(116年/2027)行事曆資料 ---
LONGTIAN_EVENTS = [
    {
        "name": "丙午年十二月祭改",
        "lunar": "12月24日",
        "solar": "2027-01-31",
        "desc": "丙午年十二正月祭改",
        "link": "https://longtiangong.github.io/homepage/1Jigai.html",
    },
    {
        "name": "丁未年正月開燈開斗",
        #! 新增：月曆上顯示的精簡活動名稱
        "calendar_label": "正月開燈開斗",
        "lunar": "1月09日",
        "solar": "2027-02-14",
        "desc": "開燈開斗日",
        "link": "https://longtiangong.github.io/homepage/2Guangming.html",
    },
    {
        "name": "二月南巡進香",
        #! 新增：南巡進香為期兩日，月曆標註兩天
        "solar_end": "2027-03-14",
        "lunar": "2月06日-07日",
        "solar": "2027-03-13",
        "desc": "南巡進香日（兩日）",
        "link": "https://longtiangong.github.io/homepage/3Jinxiang_South.html",
    },
    {
        "name": "三月玄天上帝聖誕補運及補財庫",
        "lunar": "3月03日",
        "solar": "2027-04-09",
        "desc": "補運補財庫日",
        "link": "https://longtiangong.github.io/homepage/4Shendanfamily.html",
    },
    {
        "name": "六月關聖帝君聖誕補運及補財庫",
        "lunar": "6月15日",
        "solar": "2027-07-18",
        "desc": "補運補財庫日",
        "link": "https://longtiangong.github.io/homepage/5Shendan_June.html",
    },
    {
        "name": "七月中元普度大會",
        "lunar": "7月28日",
        "solar": "2027-08-29",
        "desc": "普度日",
        "link": "https://longtiangong.github.io/homepage/6Pudu.html",
    },
    {
        "name": "九月北巡進香",
        "lunar": "8月11日",
        "solar": "2027-09-11",
        "desc": "北巡進香日",
        "link": "https://longtiangong.github.io/homepage/7Jinxiang_North.html",
    },
    {
        "name": "九月法主聖君聖誕補運及補財庫",
        "lunar": "9月04日",
        "solar": "2027-10-03",
        "desc": "補運補財庫日",
        "link": "https://longtiangong.github.io/homepage/8Shendan_September.html",
    },
]

# 天干與地支陣列
TIANGAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DIZHI = [
    "子",
    "丑",
    "寅",
    "卯",
    "辰",
    "巳",
    "午",
    "未",
    "申",
    "酉",
    "戌",
    "亥",
]
# * 11191645 增加中國農曆生肖
ZODIAC = [
    "鼠",
    "牛",
    "虎",
    "兔",
    "龍",
    "蛇",
    "馬",
    "羊",
    "猴",
    "雞",
    "狗",
    "豬",
]
LUNAR_DAY_CN = [
    "初一",
    "初二",
    "初三",
    "初四",
    "初五",
    "初六",
    "初七",
    "初八",
    "初九",
    "初十",
    "十一",
    "十二",
    "十三",
    "十四",
    "十五",
    "十六",
    "十七",
    "十八",
    "十九",
    "二十",
    "廿一",
    "廿二",
    "廿三",
    "廿四",
    "廿五",
    "廿六",
    "廿七",
    "廿八",
    "廿九",
    "三十",
]
ROC_YEAR_OFFSET = 1911
MAX_CALENDAR_YEAR = 2066
SOLAR_TERMS = [
    "冬至",
    "小寒",
    "大寒",
    "立春",
    "雨水",
    "驚蟄",
    "春分",
    "清明",
    "穀雨",
    "立夏",
    "小滿",
    "芒種",
    "夏至",
    "小暑",
    "大暑",
    "立秋",
    "處暑",
    "白露",
    "秋分",
    "寒露",
    "霜降",
    "立冬",
    "小雪",
    "大雪",
]


def format_roc_year(solar_year):
  return f"民國{solar_year - ROC_YEAR_OFFSET}年({solar_year}年)"


def solar_year_from_roc_year(roc_year):
  return roc_year + ROC_YEAR_OFFSET


def format_solar_date(solar_date):
  return f"{format_roc_year(solar_date.year)}{solar_date:%m月%d日}"


def get_lunar_day_label(lunar_day):
  if not 1 <= lunar_day <= len(LUNAR_DAY_CN):
    raise ValueError(f"Unsupported lunar day: {lunar_day}")
  return LUNAR_DAY_CN[lunar_day - 1]


# * 11191645 增加中國農曆生肖
def get_zodiac(lunar_year):
  """依據農曆年份換算中國十二生肖"""
  return ZODIAC[(lunar_year - 4) % 12]


def get_year_ganzhi_str(lunar_year):
  """依據農曆年份計算歲次天干地支"""
  tg = TIANGAN[(lunar_year - 4) % 10]
  dz = DIZHI[(lunar_year - 4) % 12]
  return f"{tg}{dz}"


def find_years_by_ganzhi(tg, dz, reference_lunar_year, max_age=120):
  """依據天干與地支反推近 120 年內符合的農曆出生年份與年齡"""
  tg_idx = TIANGAN.index(tg)
  dz_idx = DIZHI.index(dz)
  # 六十甲子中，天干與地支的索引奇偶性必須一致
  if tg_idx % 2 != dz_idx % 2:
    return []

  # 計算六十甲子序號 (0 = 甲子, ..., 59 = 癸亥)
  cycle_index = (6 * tg_idx - 5 * dz_idx) % 60
  matches = []
  for lunar_year in range(reference_lunar_year, reference_lunar_year - max_age, -1):
    if (lunar_year - 4) % 60 == cycle_index:
      virtual_age = reference_lunar_year - lunar_year + 1
      matches.append(
          {
              "lunar_year": lunar_year,
              "roc_year": lunar_year - ROC_YEAR_OFFSET,
              "zodiac": get_zodiac(lunar_year),
              "virtual_age": virtual_age,
              "actual_age_range": (
                  f"{max(0, virtual_age - 2)} ~ {max(0, virtual_age - 1)} 歲"
                  if virtual_age > 1
                  else "0 ~ 1 歲"
              ),
          }
      )
  return matches


def calculate_age(birth_date, current_date):
  age = current_date.year - birth_date.year
  if (current_date.month, current_date.day) < (
      birth_date.month,
      birth_date.day,
  ):
    age -= 1
  return age


def get_solar_term(day_obj):
  if not day_obj.hasJieQi():
    return None
  return SOLAR_TERMS[day_obj.getJieQi()]


def get_lunar_month_solar_dates(lunar_year, lunar_month_value):
  lunar_month = abs(lunar_month_value)
  is_leap_month = lunar_month_value < 0
  expected_lunar_month = -lunar_month if is_leap_month else lunar_month
  first_day_obj = sxtwl.fromLunar(lunar_year, lunar_month, 1, is_leap_month)
  if (
      first_day_obj.getLunarYear(),
      first_day_obj.getLunarMonth(),
      first_day_obj.getLunarDay(),
  ) != (lunar_year, expected_lunar_month, 1):
    raise ValueError("所選農曆月份不存在，請確認年份與月份。")

  first_solar_date = date(
      first_day_obj.getSolarYear(),
      first_day_obj.getSolarMonth(),
      first_day_obj.getSolarDay(),
  )
  solar_dates = []
  for lunar_day in range(1, 31):
    solar_date = first_solar_date + datetime.timedelta(days=lunar_day - 1)
    day_obj = sxtwl.fromSolar(solar_date.year, solar_date.month, solar_date.day)
    if (
        day_obj.getLunarYear(),
        day_obj.getLunarMonth(),
        day_obj.getLunarDay(),
    ) != (lunar_year, expected_lunar_month, lunar_day):
      break
    solar_dates.append(solar_date)
  return solar_dates


def select_solar_calendar_date(solar_date):
  st.session_state.selected_solar_date = solar_date
  st.session_state.calendar_roc_year = solar_date.year - ROC_YEAR_OFFSET
  st.session_state.calendar_month = solar_date.month
  st.session_state.calendar_day = solar_date.day


def select_lunar_calendar_solar_date(solar_date):
  day_obj = sxtwl.fromSolar(solar_date.year, solar_date.month, solar_date.day)
  st.session_state.lunar_calendar_roc_year = (
      day_obj.getLunarYear() - ROC_YEAR_OFFSET
  )
  st.session_state.lunar_calendar_month = day_obj.getLunarMonth()
  st.session_state.lunar_calendar_day_selection = day_obj.getLunarDay()


def render_date_conversion(
    day_obj, selected_date, today, has_birth_time, birth_hour, results_key
):
  lunar_year = day_obj.getLunarYear()
  lunar_month = day_obj.getLunarMonth()
  lunar_day = day_obj.getLunarDay()
  zodiac_str = get_zodiac(lunar_year)

  month_cn = [
      "正",
      "二",
      "三",
      "四",
      "五",
      "六",
      "七",
      "八",
      "九",
      "十",
      "冬",
      "臘",
  ]
  month_label = (
      f"閏{month_cn[abs(lunar_month) - 1]}月"
      if lunar_month < 0
      else f"{month_cn[lunar_month - 1]}月"
  )
  lunar_str = (
      f"農曆 {lunar_year}年 (肖{zodiac_str}) "
      f"{month_label}{get_lunar_day_label(lunar_day)}"
  )

  year_gz = get_ganzhi(day_obj, "year")
  month_gz = get_ganzhi(day_obj, "month")
  day_gz = get_ganzhi(day_obj, "day")
  y_gz = f"{TIANGAN[year_gz.tg]}{DIZHI[year_gz.dz]}年"
  m_gz = f"{TIANGAN[month_gz.tg]}{DIZHI[month_gz.dz]}月"
  d_gz = f"{TIANGAN[day_gz.tg]}{DIZHI[day_gz.dz]}日"
  solar_term = get_solar_term(day_obj)
  if selected_date > today:
    actual_age = virtual_age = "尚未出生"
  else:
    actual_age = f"{calculate_age(selected_date, today)} 歲"
    current_lunar_year = sxtwl.fromSolar(
        today.year, today.month, today.day
    ).getLunarYear()
    virtual_age = f"{current_lunar_year - lunar_year + 1} 歲"

  st.success("✨ 查詢結果對照：")
  with st.container(key=results_key):
    st.metric("國曆日期", format_solar_date(selected_date))
    st.metric("農曆日期", lunar_str)
    st.metric("農曆生肖", f"屬{zodiac_str}")
    st.metric("天干地支", f"{y_gz} {m_gz} {d_gz}")
    st.metric("實歲", actual_age)
    st.metric("虛歲", virtual_age)
    st.metric("二十四節氣", solar_term or "非節氣日")
  st.caption(
      "年齡以所選日期作為生日；實歲依國曆生日計算，"
      "虛歲以農曆年為界，出生當年算一歲。"
  )

  if has_birth_time:
    st.info(
        f"🔮 生辰時辰轉換結果：**{get_shichen(birth_hour)}**（對應時間點："
        f" {birth_hour:02d}:00）"
    )


def render_ganzhi_age_lookup(today, key_prefix=""):
  st.markdown("---")
  st.subheader("2. 輸入天干地支查詢年齡")
  st.write("選擇出生年歲次的天干與地支，系統將自動推算近 120 年內對應的出生年份、生肖與年齡。")

  key_prefix = f"{key_prefix}_" if key_prefix else ""
  gz_col1, gz_col2 = st.columns(2)
  with gz_col1:
    selected_tg = st.selectbox(
        "選擇天干", options=TIANGAN, key=f"{key_prefix}ganzhi_tg"
    )
  with gz_col2:
    selected_dz = st.selectbox(
        "選擇地支", options=DIZHI, key=f"{key_prefix}ganzhi_dz"
    )

  current_lunar_year = sxtwl.fromSolar(
      today.year, today.month, today.day
  ).getLunarYear()
  current_year_gz = get_year_ganzhi_str(current_lunar_year)
  matched_years = find_years_by_ganzhi(
      selected_tg, selected_dz, current_lunar_year, max_age=120
  )

  if not matched_years:
    st.warning(
        f"⚠️ 「**{selected_tg}{selected_dz}年**」不屬於傳統六十甲子組合"
        "（陽干配陽支、陰干配陰支），請重新選擇天干或地支。"
    )
  else:
    st.success(
        f"✨ 查詢歲次：**{selected_tg}{selected_dz}年**（肖{matched_years[0]['zodiac']}）"
        f"｜目前農曆基準年為 **{current_year_gz}年（{format_roc_year(current_lunar_year)}）**"
    )
    for item in matched_years:
      roc_label = (
          f"民國{item['roc_year']}年"
          if item["roc_year"] > 0
          else f"民前{abs(item['roc_year']) + 1}年"
      )
      st.info(
          f"📅 **{roc_label}（西元 {item['lunar_year']} 年）** — "
          f"虛歲：**{item['virtual_age']} 歲** ｜ 實歲約：**{item['actual_age_range']}**"
      )
    st.caption(
        "註：六十甲子每 60 年循環一次；虛歲依農曆年計算（出生當年算 1 歲），"
        "實歲視當年度國曆生日是否已過而有 1 歲落差。"
    )


def get_shichen(hour):
  """根據24小時制判斷傳統十二時辰"""
  if hour == 23 or hour == 0:
    return "子時 (23:00 - 01:00)"
  elif 1 <= hour <= 2:
    return "丑時 (01:00 - 03:00)"
  elif 3 <= hour <= 4:
    return "寅時 (03:00 - 05:00)"
  elif 5 <= hour <= 6:
    return "卯時 (05:00 - 07:00)"
  elif 7 <= hour <= 8:
    return "辰時 (07:00 - 09:00)"
  elif 9 <= hour <= 10:
    return "巳時 (09:00 - 11:00)"
  elif 11 <= hour <= 12:
    return "午時 (11:00 - 13:00)"
  elif 13 <= hour <= 14:
    return "未時 (13:00 - 15:00)"
  elif 15 <= hour <= 16:
    return "申時 (15:00 - 17:00)"
  elif 17 <= hour <= 18:
    return "酉時 (17:00 - 19:00)"
  elif 19 <= hour <= 20:
    return "戌時 (19:00 - 21:00)"
  else:
    return "亥時 (21:00 - 23:00)"


def escape_ics_text(value):
  """Escape text values according to the iCalendar text format."""
  return (
      str(value)
      .replace("\\", "\\\\")
      .replace("\r\n", "\n")
      .replace("\r", "\n")
      .replace("\n", "\\n")
      .replace(",", "\\,")
      .replace(";", "\\;")
  )


REMINDER_LABEL_MAP = {
    30: "活動前一個月（30天）",
    14: "活動前兩週（14天）",
    7: "活動前一週（7天）",
    3: "活動前 3 天",
    0: "活動當日上午 9:30",
}


def generate_ics(
    event_name,
    event_date,
    description,
    url,
    event_time=None,
    reminder_days=14,
    event_end_date=None,
):
  """產生含日曆提醒的 Google 日曆匯入用 .ics 檔案內容。"""
  uid = uuid.uuid5(
      uuid.NAMESPACE_URL,
      f"longtiangong:{event_name}:{event_date}:{event_time or 'all-day'}",
  )
  stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  event_lines = [
      "BEGIN:VEVENT",
      f"UID:{uid}@longtiangong.calendar",
      f"DTSTAMP:{stamp}",
      f"SUMMARY:{escape_ics_text(event_name)}",
      f"DESCRIPTION:{escape_ics_text(description)}"
      + (
          f"\\n報名連結: {escape_ics_text(url)}"
          if url
          else ""
      ),
  ]

  if event_time is None:
    end_date = event_end_date or event_date
    event_lines.extend(
        [
            f"DTSTART;VALUE=DATE:{event_date:%Y%m%d}",
            f"DTEND;VALUE=DATE:{end_date + datetime.timedelta(days=1):%Y%m%d}",
        ]
    )
  else:
    start_datetime = datetime.datetime.combine(event_date, event_time)
    end_datetime = start_datetime + datetime.timedelta(hours=1)
    event_lines.extend(
        [
            f"DTSTART:{start_datetime:%Y%m%dT%H%M%S}",
            f"DTEND:{end_datetime:%Y%m%dT%H%M%S}",
        ]
    )

  reminder_days_list = (
      [reminder_days]
      if isinstance(reminder_days, int)
      else reminder_days or []
  )
  for days in reminder_days_list:
    if days == 0:
      # *6 全天活動的當日提醒設定於上午 9:30。
      trigger = "PT9H30M" if event_time is None else "PT0M"
    elif event_time is None:
      # 7 全天活動以午夜開始；提前 14 小時 30 分即為指定日期上午 9:30。
      adjusted_days = days - 1
      trigger = (
          f"-P{adjusted_days}DT14H30M"
          if adjusted_days
          else "-PT14H30M"
      )
    else:
      trigger = f"-P{days}D"
    reminder_label = REMINDER_LABEL_MAP.get(
        days, f"活動前 {days} 天" if days else "活動當日"
    )
    event_lines.extend(
        [
            "BEGIN:VALARM",
            f"TRIGGER:{trigger}",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{escape_ics_text(event_name)} - {reminder_label}",
            "END:VALARM",
        ]
    )
  event_lines.append("END:VEVENT")
  return "\r\n".join(
      [
          "BEGIN:VCALENDAR",
          "VERSION:2.0",
          "PRODID:-//LongTianGong//Calendar//ZH",
          *event_lines,
          "END:VCALENDAR",
          "",
      ]
  )


def generate_annual_events_ics(events, reminder_days):
  """將龍天宮年度活動整合為單一可匯入的 iCalendar 檔案。"""
  calendar_lines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//LongTianGong//Calendar//ZH",
  ]
  for event in events:
    event_date = datetime.datetime.strptime(event["solar"], "%Y-%m-%d").date()
    event_end_date = datetime.datetime.strptime(
        event.get("solar_end", event["solar"]), "%Y-%m-%d"
    ).date()
    event_ics = generate_ics(
        f"【龍天宮】{event['name']}",
        event_date,
        event["desc"],
        event["link"],
        reminder_days=reminder_days,
        event_end_date=event_end_date,
    )
    event_lines = event_ics.splitlines()
    event_start = event_lines.index("BEGIN:VEVENT")
    event_end = event_lines.index("END:VEVENT", event_start)
    calendar_lines.extend(event_lines[event_start:event_end + 1])

  calendar_lines.extend(["END:VCALENDAR", ""])
  return "\r\n".join(calendar_lines)


def generate_lunar_monthly_ics(year, reminder_time):
  """產生指定國曆年度農曆初一、十五的提醒日曆。"""
  event_components = []
  month_cn = [
      "正",
      "二",
      "三",
      "四",
      "五",
      "六",
      "七",
      "八",
      "九",
      "十",
      "冬",
      "臘",
  ]

  current_date = date(year, 1, 1)
  final_date = date(year, 12, 31)
  while current_date <= final_date:
    lunar_day_obj = sxtwl.fromSolar(
        current_date.year, current_date.month, current_date.day
    )
    lunar_day = lunar_day_obj.getLunarDay()
    if lunar_day in (1, 15):
      lunar_month_value = lunar_day_obj.getLunarMonth()
      lunar_month = abs(lunar_month_value)
      day_label = "初一" if lunar_day == 1 else "十五"
      event_name = (
          f"龍天宮農曆{'閏' if lunar_month_value < 0 else ''}"
          f"{month_cn[lunar_month - 1]}月{day_label}參拜提醒"
      )
      single_event_ics = generate_ics(
          event_name,
          current_date,
          "農曆初一、十五敬香祈福提醒。",
          "",
          event_time=reminder_time,
          reminder_days=0,
      )
      event_lines = single_event_ics.splitlines()
      event_start = event_lines.index("BEGIN:VEVENT")
      event_end = event_lines.index("END:VEVENT", event_start)
      event_components.append(event_lines[event_start:event_end + 1])
    current_date += datetime.timedelta(days=1)

  calendar_lines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//LongTianGong//Calendar//ZH",
  ]
  for event_lines in event_components:
    calendar_lines.extend(event_lines)
  calendar_lines.extend(["END:VCALENDAR", ""])
  return "\r\n".join(calendar_lines)


def get_ganzhi(day_obj, target):
  """相容新版/舊版 sxtwl 的干支取值 API。"""
  getter_name = {
      "year": "getYearGZ",
      "month": "getMonthGZ",
      "day": "getDayGZ",
  }.get(target)
  if not getter_name:
    raise ValueError(f"Unsupported Ganzhi target: {target}")

  getter = getattr(day_obj, getter_name, None)
  if callable(getter):
    gz = getter()
  else:
    legacy_getter = getattr(day_obj, f"{target}GZ", None)
    if callable(legacy_getter):
      gz = legacy_getter()
    else:
      raise AttributeError(
          f"{type(day_obj).__name__} object has no attribute '{getter_name}'"
      )

  if hasattr(gz, "gz"):
    return gz.gz
  return gz


# --- 側邊欄導覽 ---
st.sidebar.title("🏮 龍天宮導覽選單")
app_mode = st.sidebar.radio(
    "選擇功能選項：", ["一、 萬年曆與個人提醒", "二、 龍天宮法會及進香活動"]
)

st.sidebar.markdown("---")
st.sidebar.info(
    "💡 **提示**：本 App 可直接加入手機主畫面瀏覽，隨時查看農曆、宮中行事曆及專屬報名連結！"
)

# ==========================================
# 選項一：萬年曆與個人提醒
# ==========================================
if app_mode == "一、 萬年曆與個人提醒":
  st.title("📅 龍天宮萬年曆與時辰換算")
  st.write(
      "查詢國曆/農曆對照、天干地支、生辰時辰，並可自訂活動與設定提醒（支援匯出至 Google"
      " 日曆）。"
  )

  tab1, tab2, tab3 = st.tabs(
      ["🔍 國曆查農曆", "🔍 農曆查國曆", "⏰ 龍天宮行事曆與個人提醒設定"]
  )
  today = date.today()

  with tab1:
    st.subheader("1. 國曆日期查詢")
    if "selected_solar_date" not in st.session_state:
      st.session_state.selected_solar_date = today
    selected_date = st.session_state.selected_solar_date
    st.session_state.setdefault(
        "calendar_roc_year", selected_date.year - ROC_YEAR_OFFSET
    )
    st.session_state.setdefault("calendar_month", selected_date.month)
    st.session_state.setdefault("calendar_day", selected_date.day)
    calendar_year = solar_year_from_roc_year(
        st.session_state.calendar_roc_year
    )
    calendar_month = st.session_state.calendar_month
    days_in_month = calendar.monthrange(calendar_year, calendar_month)[1]
    if st.session_state.calendar_day not in range(1, days_in_month + 1):
      st.session_state.calendar_day = min(
          max(st.session_state.calendar_day, 1), days_in_month
      )
    calendar_day = st.session_state.calendar_day
    selected_date = date(calendar_year, calendar_month, calendar_day)
    st.session_state.selected_solar_date = selected_date
    # 2 保存手機月曆與結果文字的縮放倍率
    st.session_state.setdefault("calendar_text_zoom", 1.0)
    # 3 跑馬燈提醒：選中宮中活動時，於月曆正下方顯示

    date_heading, today_button = st.columns([4, 1])
    with date_heading:
      st.markdown(
          f"<h2 style='text-align:center; margin-bottom:0.5rem'>"
          f"{format_solar_date(selected_date)}</h2>",
          unsafe_allow_html=True,
      )
    with today_button:
      if st.button("📅 回到今天", use_container_width=True):
        st.session_state.selected_solar_date = today
        st.session_state.calendar_roc_year = today.year - ROC_YEAR_OFFSET
        st.session_state.calendar_month = today.month
        st.session_state.calendar_day = today.day
        st.rerun()

    with st.container(key="calendar_controls"):
      # 3 直接輸入年份，避免長下拉清單佔版面且難以快速定位
      year_col, month_col, day_col = st.columns([1, 1, 1])
      with year_col:
        calendar_roc_year = st.number_input(
            "選擇民國年份",
            min_value=0,
            max_value=MAX_CALENDAR_YEAR - ROC_YEAR_OFFSET,
            step=1,
            format="%d",
            key="calendar_roc_year",
            label_visibility="collapsed",
        )
        calendar_year = solar_year_from_roc_year(calendar_roc_year)
        st.caption(format_roc_year(calendar_year))
      with month_col:
        available_months = list(range(1, 13))
        if st.session_state.calendar_month not in available_months:
          st.session_state.calendar_month = available_months[-1]
        calendar_month = st.selectbox(
            "選擇月份",
            options=available_months,
            format_func=lambda month: f"{month}月",
            key="calendar_month",
            label_visibility="collapsed",
        )
      with day_col:
        calendar_day = st.selectbox(
            "選擇日期",
            options=range(1, days_in_month + 1),
            format_func=lambda day: f"{day}日",
            key="calendar_day",
            label_visibility="collapsed",
        )

      # 2 手機字體縮放：提供不依賴瀏覽器手勢的放大/縮小按鈕
      zoom_out_col, zoom_in_col = st.columns([1, 1])
      with zoom_out_col:
        if st.button(
            "A−",
            key="calendar_zoom_out",
            use_container_width=True,
            disabled=st.session_state.calendar_text_zoom <= 0.7,
        ):
          st.session_state.calendar_text_zoom = max(
              0.7, round(st.session_state.calendar_text_zoom - 0.2, 1)
          )
      with zoom_in_col:
        if st.button(
            "A+",
            key="calendar_zoom_in",
            use_container_width=True,
            disabled=st.session_state.calendar_text_zoom >= 1.8,
        ):
          st.session_state.calendar_text_zoom = min(
              1.8, round(st.session_state.calendar_text_zoom + 0.2, 1)
          )
      calendar_text_zoom = st.session_state.calendar_text_zoom
      st.caption(f"文字大小：{round(calendar_text_zoom * 100)}%")

    month_weeks = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdayscalendar(
        calendar_year, calendar_month
    )
    #! 新增：將年度活動日期展開為月曆查詢索引（支援多日活動）
    calendar_events_by_date = {}
    for event in LONGTIAN_EVENTS:
      event_date = datetime.datetime.strptime(
          event["solar"], "%Y-%m-%d"
      ).date()
      event_end_date = datetime.datetime.strptime(
          event.get("solar_end", event["solar"]), "%Y-%m-%d"
      ).date()
      while event_date <= event_end_date:
        calendar_events_by_date.setdefault(event_date, []).append(
            event.get("calendar_label", event["name"])
        )
        event_date += datetime.timedelta(days=1)
    #! 新增結束

    # 1 手機月曆：縮小日期格字體，並讓農曆文字完整顯示
    #! 新增：窄螢幕維持七欄月曆，避免 Streamlit 自動堆疊欄位
    st.markdown(
        f"""
        <style>
        /* # 1 手機月曆：縮小文字並讓農曆標籤完整顯示 */
        /* # 1 手機查詢結果：縮小文字並允許換行，避免內容遭截斷 */
        /* # 2 A−／A+ 縮放倍率同步套用至月曆格與查詢結果 */
        @keyframes calendar-event-scroll {{
          from {{ transform: translateX(0); }}
          to {{ transform: translateX(-50%); }}
        }}
        .st-key-calendar_event_ticker,
        .st-key-lunar_calendar_event_ticker {{
          overflow: hidden;
          margin: 0.5rem 0;
          padding: 0.65rem 0;
          color: #c00;
          background: #fff3f3;
          border-radius: 0.4rem;
          font-weight: bold;
          font-size: {0.9 * calendar_text_zoom:.2f}rem;
          line-height: 1.6;
        }}
        /* # 5 跑馬燈文字垂直置中，避免貼近背景邊緣而被裁切 */
        .st-key-calendar_event_ticker [data-testid="stMarkdownContainer"],
        .st-key-lunar_calendar_event_ticker [data-testid="stMarkdownContainer"] {{
          display: flex;
          align-items: center;
          min-height: 2.6em;
        }}
        /* # *6 微調跑馬燈文字位置，避免視覺上偏低 */
        .st-key-calendar_event_ticker .event-marquee-track span,
        .st-key-lunar_calendar_event_ticker .event-marquee-track span {{
          position: relative;
          top: -7px;
        }}
        .st-key-calendar_event_ticker .event-marquee-track,
        .st-key-lunar_calendar_event_ticker .event-marquee-track {{
          display: flex;
          align-items: center;
          width: max-content;
          min-height: 100%;
          animation: calendar-event-scroll 16s linear infinite;
        }}
        .st-key-calendar_event_ticker .event-marquee-track span,
        .st-key-lunar_calendar_event_ticker .event-marquee-track span {{
          flex: 0 0 auto;
          display: block;
          padding-right: 2rem;
          line-height: 1.6;
        }}
        @media (prefers-reduced-motion: reduce) {{
          .st-key-calendar_event_ticker .event-marquee-track,
          .st-key-lunar_calendar_event_ticker .event-marquee-track {{
            animation: none;
          }}
        }}
        @media (max-width: 768px) {{
          .st-key-calendar_controls [data-testid="stHorizontalBlock"],
          .st-key-lunar_calendar_controls [data-testid="stHorizontalBlock"] {{
            flex-wrap: nowrap !important;
            gap: 0.35rem !important;
          }}
          .st-key-calendar_controls [data-testid="stColumn"],
          .st-key-lunar_calendar_controls [data-testid="stColumn"] {{
            flex: 1 1 0% !important;
            width: 0 !important;
            min-width: 0 !important;
            padding: 0 !important;
          }}
          .st-key-calendar_month_grid [data-testid="stVerticalBlock"],
          .st-key-lunar_calendar_month_grid [data-testid="stVerticalBlock"] {{
            gap: 0.12rem !important;
          }}
          .st-key-calendar_month_grid [data-testid="stHorizontalBlock"],
          .st-key-lunar_calendar_month_grid [data-testid="stHorizontalBlock"] {{
            flex-wrap: nowrap !important;
            gap: 0.08rem !important;
          }}
          .st-key-calendar_month_grid [data-testid="stColumn"],
          .st-key-lunar_calendar_month_grid [data-testid="stColumn"] {{
            flex: 1 1 0% !important;
            width: 0 !important;
            min-width: 0 !important;
            padding: 0 !important;
          }}
          .st-key-calendar_month_grid button,
          .st-key-lunar_calendar_month_grid button {{
            min-height: {1.2 * calendar_text_zoom:.2f}rem !important;
            height: {1.2 * calendar_text_zoom:.2f}rem !important;
            padding: 0 !important;
            font-size: {0.65 * calendar_text_zoom:.2f}rem !important;
            line-height: 1 !important;
          }}
          .st-key-calendar_month_grid [data-testid="stMarkdownContainer"] p,
          .st-key-lunar_calendar_month_grid [data-testid="stMarkdownContainer"] p {{
            margin: 0 !important;
            padding: 0 !important;
            font-size: {0.55 * calendar_text_zoom:.2f}rem !important;
            line-height: {0.75 * calendar_text_zoom:.2f}rem !important;
          }}
          .st-key-calendar_month_grid [data-testid="stMarkdownContainer"],
          .st-key-lunar_calendar_month_grid [data-testid="stMarkdownContainer"] {{
            overflow: visible;
          }}
          .st-key-calendar_month_grid [data-testid="stMarkdownContainer"] div,
          .st-key-lunar_calendar_month_grid [data-testid="stMarkdownContainer"] div {{
            white-space: normal;
            overflow: visible;
            overflow-wrap: anywhere;
          }}
          .st-key-calendar_month_grid .lunar-label,
          .st-key-lunar_calendar_month_grid .lunar-label {{
            font-size: {0.55 * calendar_text_zoom:.2f}rem !important;
            line-height: {0.75 * calendar_text_zoom:.2f}rem !important;
            overflow-wrap: normal !important;
            word-break: keep-all;
          }}
          .st-key-calendar_month_grid .event-label,
          .st-key-lunar_calendar_month_grid .event-label,
          .st-key-lunar_calendar_month_grid .solar-term-label {{
            font-size: {0.5 * calendar_text_zoom:.2f}rem !important;
            line-height: {0.65 * calendar_text_zoom:.2f}rem !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: clip;
          }}
        }}
        @media (max-width: 768px) {{
          .st-key-calendar_results [data-testid="stHorizontalBlock"],
          .st-key-lunar_calendar_results [data-testid="stHorizontalBlock"] {{
            flex-wrap: wrap !important;
            gap: 0.25rem !important;
          }}
          .st-key-calendar_results [data-testid="stColumn"],
          .st-key-lunar_calendar_results [data-testid="stColumn"] {{
            flex: 1 1 100% !important;
            width: 100% !important;
            min-width: 100% !important;
          }}
          .st-key-calendar_results [data-testid="stMetricLabel"],
          .st-key-lunar_calendar_results [data-testid="stMetricLabel"] {{
            font-size: {0.7 * calendar_text_zoom:.2f}rem !important;
          }}
          .st-key-calendar_results [data-testid="stMetricValue"],
          .st-key-calendar_results [data-testid="stMetricValue"] p,
          .st-key-lunar_calendar_results [data-testid="stMetricValue"],
          .st-key-lunar_calendar_results [data-testid="stMetricValue"] p {{
            font-size: {0.85 * calendar_text_zoom:.2f}rem !important;
            line-height: {1.2 * calendar_text_zoom:.2f} !important;
            margin: 0 !important;
            white-space: normal !important;
            overflow: visible !important;
            overflow-wrap: anywhere !important;
            word-break: normal !important;
          }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key="calendar_month_grid"):
      weekdays = st.columns(7)
      for column, weekday in zip(
          weekdays, ["日", "一", "二", "三", "四", "五", "六"]
      ):
        column.markdown(
            f"<div style='text-align:center;font-weight:bold'>{weekday}</div>",
            unsafe_allow_html=True,
        )

      solar_terms_in_month = []
      for week in month_weeks:
        day_columns = st.columns(7)
        for column, day in zip(day_columns, week):
          if day == 0:
            continue
          solar_date = date(calendar_year, calendar_month, day)
          calendar_day_obj = sxtwl.fromSolar(
              solar_date.year, solar_date.month, solar_date.day
          )
          lunar_day_label = get_lunar_day_label(
              calendar_day_obj.getLunarDay()
          )
          solar_term = get_solar_term(calendar_day_obj)
          if solar_term:
            solar_terms_in_month.append(
                f"{solar_date:%m月%d日} {solar_term}"
            )
          calendar_event_labels = calendar_events_by_date.get(solar_date, [])
          with column:
            st.button(
                str(day),
                key=f"calendar-day-{calendar_year}-{calendar_month}-{day}",
                type="primary" if solar_date == selected_date else "secondary",
                use_container_width=True,
                on_click=select_solar_calendar_date,
                args=(solar_date,),
            )
            st.markdown(
                f"<div class='lunar-label' style='text-align:center;"
                f"font-size:0.75rem;line-height:1;margin-top:-0.25rem'>"
                f"{lunar_day_label}</div>",
                unsafe_allow_html=True,
            )
            if solar_term:
              st.markdown(
                  f"<div class='solar-term-label' style='text-align:center;"
                  f"color:#16803c;font-size:0.65rem;line-height:1'>"
                  f"{solar_term}</div>",
                  unsafe_allow_html=True,
              )
            #! 新增：在農曆日期下方以紅字顯示宮中活動
            for event_label in calendar_event_labels:
              st.markdown(
                  f"<div class='event-label' style='text-align:center;"
                  f"color:#d00;font-size:0.7rem;"
                  f"line-height:1;white-space:nowrap;overflow:hidden;"
                  f"text-overflow:clip'>{html.escape(event_label)}</div>",
                  unsafe_allow_html=True,
              )
            #! 新增結束

    st.caption(f"本月節氣：{'、'.join(solar_terms_in_month)}")

    # 3 選到年度活動日期時，在月曆下方顯示醒目的活動跑馬燈
    selected_calendar_events = calendar_events_by_date.get(selected_date, [])
    if selected_calendar_events:
      ticker_text = "  🏮 ✦  ".join(selected_calendar_events)
      with st.container(key="calendar_event_ticker"):
        st.markdown(
            f"<div class='event-marquee-track'>"
            f"<span>{html.escape(ticker_text)}</span>"
            f"<span aria-hidden='true'>{html.escape(ticker_text)}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

    has_birth_time = st.checkbox(
        "是否加入出生時辰換算？", key="solar_has_birth_time"
    )
    birth_hour = 12
    if has_birth_time:
      birth_hour = st.number_input(
          "輸入出生小時（24小時制）",
          min_value=0,
          max_value=23,
          value=12,
          step=1,
          format="%d",
          help="請輸入 0 至 23，例如下午 3 點請輸入 15。",
      )

    try:
      day_obj = sxtwl.fromSolar(
          selected_date.year, selected_date.month, selected_date.day
      )
      render_date_conversion(
          day_obj,
          selected_date,
          today,
          has_birth_time,
          birth_hour,
          results_key="calendar_results",
      )
      st.caption("手機請使用 A−／A+ 按鈕調整文字大小。")
    except Exception as e:
      st.error(f"日期計算發生錯誤：{e}")

    render_ganzhi_age_lookup(today)

  with tab2:
    st.subheader("1. 農曆日期查詢")
    today_lunar_obj = sxtwl.fromSolar(today.year, today.month, today.day)
    today_lunar_year = today_lunar_obj.getLunarYear()
    today_lunar_month = today_lunar_obj.getLunarMonth()
    today_lunar_day = today_lunar_obj.getLunarDay()
    st.session_state.setdefault(
        "lunar_calendar_roc_year", today_lunar_year - ROC_YEAR_OFFSET
    )
    lunar_roc_year = st.session_state.lunar_calendar_roc_year
    lunar_year = solar_year_from_roc_year(lunar_roc_year)

    month_cn = [
        "正",
        "二",
        "三",
        "四",
        "五",
        "六",
        "七",
        "八",
        "九",
        "十",
        "冬",
        "臘",
    ]
    run_month = sxtwl.getRunMonth(lunar_year)
    lunar_month_options = list(range(1, 13))
    if run_month:
      lunar_month_options.insert(run_month, -run_month)
    default_lunar_month = (
        today_lunar_month if lunar_year == today_lunar_year else 1
    )
    if (
        st.session_state.get("lunar_calendar_month")
        not in lunar_month_options
    ):
      st.session_state.lunar_calendar_month = default_lunar_month
    lunar_month_value = st.session_state.lunar_calendar_month
    lunar_month = abs(lunar_month_value)
    is_leap_month = lunar_month_value < 0
    lunar_month_solar_dates = get_lunar_month_solar_dates(
        lunar_year, lunar_month_value
    )
    if not lunar_month_solar_dates:
      raise ValueError("找不到所選農曆月份的國曆日期。")
    default_lunar_day = (
        today_lunar_day
        if (
            lunar_year == today_lunar_year
            and lunar_month_value == today_lunar_month
        )
        else 1
    )
    initial_lunar_day = st.session_state.get(
        "lunar_calendar_selected_day", default_lunar_day
    )
    st.session_state.setdefault(
        "lunar_calendar_day_selection", initial_lunar_day
    )
    if (
        st.session_state.lunar_calendar_day_selection
        not in range(1, len(lunar_month_solar_dates) + 1)
    ):
      st.session_state.lunar_calendar_day_selection = default_lunar_day
    selected_lunar_day = st.session_state.lunar_calendar_day_selection
    selected_solar_date = lunar_month_solar_dates[selected_lunar_day - 1]
    lunar_month_label = (
        f"閏{month_cn[lunar_month - 1]}月"
        if is_leap_month
        else f"{month_cn[lunar_month - 1]}月"
    )

    date_heading, today_button = st.columns([4, 1])
    with date_heading:
      st.markdown(
          f"<h2 style='text-align:center; margin-bottom:0.5rem'>"
          f"{format_roc_year(lunar_year)}{lunar_month_label}"
          f"{get_lunar_day_label(selected_lunar_day)}日</h2>",
          unsafe_allow_html=True,
      )
    with today_button:
      if st.button("📅 回到今天", use_container_width=True, key="lunar_today"):
        st.session_state.lunar_calendar_roc_year = (
            today_lunar_year - ROC_YEAR_OFFSET
        )
        st.session_state.lunar_calendar_month = today_lunar_month
        st.session_state.lunar_calendar_day_selection = today_lunar_day
        st.rerun()

    st.session_state.setdefault("calendar_text_zoom", 1.0)
    with st.container(key="lunar_calendar_controls"):
      year_col, month_col, day_col = st.columns([1, 1, 1])
      with year_col:
        st.number_input(
            "選擇民國年份",
            min_value=0,
            max_value=MAX_CALENDAR_YEAR - ROC_YEAR_OFFSET,
            step=1,
            format="%d",
            key="lunar_calendar_roc_year",
            label_visibility="collapsed",
        )
        st.caption(format_roc_year(lunar_year))
      with month_col:
        st.selectbox(
            "選擇農曆月份",
            options=lunar_month_options,
            format_func=lambda month: (
                f"閏{month_cn[abs(month) - 1]}月"
                if month < 0
                else f"{month_cn[month - 1]}月"
            ),
            key="lunar_calendar_month",
            label_visibility="collapsed",
        )
      with day_col:
        st.selectbox(
            "選擇農曆日期",
            options=range(1, len(lunar_month_solar_dates) + 1),
            format_func=lambda day: f"{get_lunar_day_label(day)}日",
            key="lunar_calendar_day_selection",
            label_visibility="collapsed",
        )

      zoom_out_col, zoom_in_col = st.columns([1, 1])
      with zoom_out_col:
        if st.button(
            "A−",
            key="lunar_calendar_zoom_out",
            use_container_width=True,
            disabled=st.session_state.calendar_text_zoom <= 0.7,
        ):
          st.session_state.calendar_text_zoom = max(
              0.7, round(st.session_state.calendar_text_zoom - 0.2, 1)
          )
      with zoom_in_col:
        if st.button(
            "A+",
            key="lunar_calendar_zoom_in",
            use_container_width=True,
            disabled=st.session_state.calendar_text_zoom >= 1.8,
        ):
          st.session_state.calendar_text_zoom = min(
              1.8, round(st.session_state.calendar_text_zoom + 0.2, 1)
          )
      calendar_text_zoom = st.session_state.calendar_text_zoom
      st.caption(f"文字大小：{round(calendar_text_zoom * 100)}%")

    lunar_solar_year = selected_solar_date.year
    lunar_solar_month = selected_solar_date.month
    lunar_solar_month_weeks = calendar.Calendar(
        firstweekday=calendar.SUNDAY
    ).monthdayscalendar(lunar_solar_year, lunar_solar_month)
    with st.container(key="lunar_calendar_month_grid"):
      weekdays = st.columns(7)
      for column, weekday in zip(
          weekdays, ["日", "一", "二", "三", "四", "五", "六"]
      ):
        column.markdown(
            f"<div style='text-align:center;font-weight:bold'>{weekday}</div>",
            unsafe_allow_html=True,
        )

      solar_terms_in_lunar_month = []
      for week in lunar_solar_month_weeks:
        day_columns = st.columns(7)
        for column, solar_day in zip(day_columns, week):
          if solar_day == 0:
            continue
          solar_date = date(lunar_solar_year, lunar_solar_month, solar_day)
          solar_day_obj = sxtwl.fromSolar(
              solar_date.year, solar_date.month, solar_date.day
          )
          lunar_day_label = get_lunar_day_label(
              solar_day_obj.getLunarDay()
          )
          solar_term = get_solar_term(solar_day_obj)
          if solar_term:
            solar_terms_in_lunar_month.append(
                f"{solar_date:%m月%d日} {solar_term}"
            )
          with column:
            st.button(
                str(solar_day),
                key=(
                    f"lunar-calendar-solar-day-{lunar_solar_year}-"
                    f"{lunar_solar_month}-{solar_day}"
                ),
                type=(
                    "primary"
                    if solar_date == selected_solar_date
                    else "secondary"
                ),
                use_container_width=True,
                on_click=select_lunar_calendar_solar_date,
                args=(solar_date,),
            )
            st.markdown(
                f"<div class='lunar-label' style='text-align:center;"
                f"font-size:0.75rem;line-height:1;margin-top:-0.25rem'>"
                f"{lunar_day_label}</div>",
                unsafe_allow_html=True,
            )
            if solar_term:
              st.markdown(
                  f"<div class='solar-term-label' style='text-align:center;"
                  f"color:#16803c;font-size:0.65rem;line-height:1'>"
                  f"{solar_term}</div>",
                  unsafe_allow_html=True,
              )
            for event_label in calendar_events_by_date.get(solar_date, []):
              st.markdown(
                  f"<div class='event-label' style='text-align:center;"
                  f"color:#d00;font-size:0.7rem;"
                  f"line-height:1;white-space:nowrap;overflow:hidden;"
                  f"text-overflow:clip'>{html.escape(event_label)}</div>",
                  unsafe_allow_html=True,
              )
    st.caption(
        f"本月節氣：{'、'.join(solar_terms_in_lunar_month) or '無'}"
    )
    selected_lunar_events = calendar_events_by_date.get(
        selected_solar_date, []
    )
    if selected_lunar_events:
      ticker_text = "  🏮 ✦  ".join(selected_lunar_events)
      with st.container(key="lunar_calendar_event_ticker"):
        st.markdown(
            f"<div class='event-marquee-track'>"
            f"<span>{html.escape(ticker_text)}</span>"
            f"<span aria-hidden='true'>{html.escape(ticker_text)}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

    has_lunar_birth_time = st.checkbox(
        "是否加入出生時辰換算？", key="lunar_has_birth_time"
    )
    lunar_birth_hour = 12
    if has_lunar_birth_time:
      lunar_birth_hour = st.number_input(
          "輸入出生小時（24小時制）",
          min_value=0,
          max_value=23,
          value=12,
          step=1,
          format="%d",
          help="請輸入 0 至 23，例如下午 3 點請輸入 15。",
          key="lunar_birth_hour",
      )

    try:
      day_obj = sxtwl.fromLunar(
          lunar_year, lunar_month, selected_lunar_day, is_leap_month
      )
      expected_lunar_month = -lunar_month if is_leap_month else lunar_month
      actual_lunar_date = (
          day_obj.getLunarYear(),
          day_obj.getLunarMonth(),
          day_obj.getLunarDay(),
      )
      if actual_lunar_date != (
          lunar_year,
          expected_lunar_month,
          selected_lunar_day,
      ):
        st.error("所選農曆日期不存在，請確認月份與日期。")
      else:
        solar_date = date(
            day_obj.getSolarYear(),
            day_obj.getSolarMonth(),
            day_obj.getSolarDay(),
        )
        render_date_conversion(
            day_obj,
            solar_date,
            today,
            has_lunar_birth_time,
            lunar_birth_hour,
            results_key="lunar_calendar_results",
        )
    except Exception as e:
      st.error(f"日期計算發生錯誤：{e}")

    render_ganzhi_age_lookup(today, key_prefix="lunar")

  with tab3:
    st.subheader("2. 龍天宮行事曆與個人提醒設定")
    st.write(
        "您可以檢視龍天宮年度行事曆，並透過下方工具產生 **Google 日曆提醒檔"
        " (.ics)**，或設定每月初一、十五提醒。"
    )
    st.info(
        "下載 .ics 後，記得要新建日曆後再匯入 Google 日曆。"
        "例如：龍天宮丁未年民國116年(2027年)年度行事曆活動，請匯入後檢查活動的通知設定。"
        
    )

    st.markdown("### 🏮 龍天宮年度行事曆活動")
    # ==========================================
    # 新增功能 2：可自選年度行事曆活動提醒時間
    # ==========================================
    annual_reminder_options = [30, 14, 7, 3, 0]
    selected_annual_reminders = st.multiselect(
        "選擇活動提醒時間（可複選，皆於該日上午 9:30 提醒）：",
        options=annual_reminder_options,
        default=[3, 0],
        format_func=lambda days: REMINDER_LABEL_MAP[days],
        key="annual_event_reminders",
    )
    if selected_annual_reminders:
      chosen_labels = "、".join(
          REMINDER_LABEL_MAP[d] for d in selected_annual_reminders
      )
      st.caption(
          f"目前設定每場活動於：**{chosen_labels}** 提醒。"
          "匯入 Google 日曆後，請確認活動通知時間符合預期。"
      )
    else:
      st.caption("目前未勾選任何提醒時間，產生的日曆檔將不包含通知提醒。")

    st.warning(
        "手機的Google 日曆預設「不會」自動覆蓋已經匯入舊資料，"
        "故建議利用電腦版建立及刪除，請參考下方操作說明。"
    )
    st.markdown(
        "[參考電腦版安裝龍天宮年度行事曆操作說明]"
        "(https://drive.google.com/file/d/1XJQ8w7d79sdzRRzZArDS4J_FKjVKdi50/view?usp=drive_link)"
    )
    st.markdown(
        "[參考電腦版移除龍天宮年度行事曆]"
        "(https://drive.google.com/file/d/11Ww0INshBIFgjc4Tughdp17ds4k3aIK4/view?usp=drive_link)"
    )
    annual_events_ics = generate_annual_events_ics(
        LONGTIAN_EVENTS, selected_annual_reminders
    )
    st.download_button(
        label="📥 下載龍天宮丁未年民國116年(2027年)年度行事曆活動 (.ics)",
        data=annual_events_ics,
        file_name="longtiangong_annual_events.ics",
        mime="text/calendar",
        key="download_annual_events",
    )

    # 4 保留可直接匯出的農曆初一、十五提醒，預設提供 2027 年
    st.markdown("### 🌕 每月農曆初一、十五固定參拜提醒")
    st.write(
        "產生所選國曆年度的農曆初一、十五參拜行程，並可設定當日提醒時間。"
    )
    lunar_year_col, lunar_time_col = st.columns(2)
    with lunar_year_col:
      lunar_calendar_roc_year = st.number_input(
          "產生民國年度",
          min_value=0,
          max_value=MAX_CALENDAR_YEAR - ROC_YEAR_OFFSET,
          value=116,
          step=1,
          format="%d",
          key="lunar_reminder_roc_year",
      )
      lunar_calendar_year = solar_year_from_roc_year(
          lunar_calendar_roc_year
      )
      st.caption(format_roc_year(lunar_calendar_year))
    with lunar_time_col:
      lunar_reminder_time = st.time_input(
          "初一、十五提醒時間",
          value=datetime.time(9, 0),
          key="lunar_reminder_time",
      )
    lunar_reminder_ics = generate_lunar_monthly_ics(
        lunar_calendar_year, lunar_reminder_time
    )
    st.download_button(
        label=(
            f"📥 下載 {format_roc_year(lunar_calendar_year)}"
            "初一、十五提醒 (.ics)"
        ),
        data=lunar_reminder_ics,
        file_name=(
            f"longtiangong_lunar_reminders_"
            f"{format_roc_year(lunar_calendar_year)}.ics"
        ),
        mime="text/calendar",
        key="download_lunar_reminders",
    )

    st.markdown("---")
    st.markdown("### ➕ 新增您的個人自訂活動與提醒")
    # 3 個人活動加入開始時間與提醒，提交後的下載按鈕置於表單外
    with st.form("custom_event_form"):
      c_name = st.text_input("活動名稱", placeholder="例如：點光明燈 / 個人還願")
      today = date.today()
      c_date_year_col, c_date_month_col, c_date_day_col = st.columns(3)
      with c_date_year_col:
        c_date_roc_year = st.number_input(
            "活動日期民國年",
            min_value=0,
            max_value=datetime.MAXYEAR - ROC_YEAR_OFFSET,
            value=today.year - 1911,
            step=1,
            format="%d",
            key="custom_event_roc_year",
        )
      with c_date_month_col:
        c_date_month = st.number_input(
            "月",
            min_value=1,
            max_value=12,
            value=today.month,
            step=1,
            format="%d",
            key="custom_event_month",
        )
      with c_date_day_col:
        c_date_day = st.number_input(
            "日",
            min_value=1,
            max_value=31,
            value=today.day,
            step=1,
            format="%d",
            key="custom_event_day",
        )
      st.caption(
          format_roc_year(solar_year_from_roc_year(c_date_roc_year))
      )
      c_time = st.time_input(
          "活動時間",
          value=datetime.time(9, 0),
          key="custom_event_time",
          help="請輸入活動開始時間；行事曆事件會設定為一小時。",
      )
      c_desc = st.text_area("備註事項", placeholder="輸入想提醒自己的內容...")
      c_reminder_days = st.selectbox(
          "提醒時間",
          options=[14, 7, 1, 0],
          format_func=lambda days: {
              14: "活動前 2 週",
              7: "活動前 1 週",
              1: "活動前 1 天",
              0: "活動當日",
          }[days],
          index=0,
      )
      submitted = st.form_submit_button("產生個人日曆提醒檔")

    if submitted:
      st.session_state.pop("custom_event_ics", None)
      if not c_name.strip():
        st.error("請先輸入活動名稱，再產生日曆提醒檔。")
      else:
        try:
          c_date = date(
              solar_year_from_roc_year(c_date_roc_year),
              c_date_month,
              c_date_day,
          )
        except ValueError:
          st.error("活動日期無效，請確認民國年月日是否存在。")
        else:
          st.session_state.custom_event_ics = generate_ics(
              f"【個人提醒】{c_name.strip()}",
              c_date,
              c_desc,
              "https://longtiangong.github.io/homepage/",
              event_time=c_time,
              reminder_days=c_reminder_days,
          )
          st.success(
              f"✅ 您的個人提醒（{format_solar_date(c_date)}）檔已產生！"
          )

    if st.session_state.get("custom_event_ics"):
      st.download_button(
          label="📥 儲存至手機/Google日曆",
          data=st.session_state.custom_event_ics,
          file_name="custom_reminder.ics",
          mime="text/calendar",
          key="download_custom_reminder",
      )




# ==========================================
# 選項二：龍天宮法會及進香活動
# ==========================================
elif app_mode == "二、 龍天宮法會及進香活動":
  st.title("🏮 龍天宮法會及進香活動專區")
  st.markdown(
      f"歡迎隨時查詢丁未年（{format_roc_year(2027)}）"
      "各項法會、點燈及進香日程。"
  )
  st.markdown(
      "官方網站首頁：[龍天宮官方網站](https://longtiangong.github.io/homepage/)"
  )
  st.markdown("---")

  # 用卡片/表格條列展示所有活動

  events_data = [
      (
          "丙午年十二月祭改",
          "農曆十二月廿四日 (116年國曆1/31) 星期日",
          "丙午年十二正月祭改",
          "https://longtiangong.github.io/homepage/1Jigai.html",
      ),
      (
          "丁未年正月光明燈太歲平安年斗",
          "農曆正月初九日 (國曆2/14) 星期日",
          "開燈開斗日",
          "https://longtiangong.github.io/homepage/2Guangming.html",
      ),
      (
          "二月南巡進香日",
          "農曆二月初六初七兩日 (國曆3/13 & 3/14) 星期六日",
          "南巡進香日",
          "https://longtiangong.github.io/homepage/3Jinxiang_South.html",
      ),
      (
          "三月玄天上帝聖誕補運及補財庫",
          "農曆三月初三日 (國曆4/9) 星期五",
          "補運補財庫日",
          "https://longtiangong.github.io/homepage/4Shendanfamily.html",
      ),
      (
          "六月關聖帝君聖誕補運及補財庫",
          "農曆六月十五日 (國曆7/18) 星期日",
          "補運補財庫日",
          "https://longtiangong.github.io/homepage/5Shendan_June.html",
      ),
      (
          "七月中元普度大會",
          "農曆七月廿八日 (國曆8/29) 星期日",
          "普度日",
          "https://longtiangong.github.io/homepage/6Pudu.html",
      ),
      (
          "九月北巡進香日",
          "農曆八月十一日 (國曆9/11) 星期六",
          "北巡進香日",
          "https://longtiangong.github.io/homepage/7Jinxiang_North.html",
      ),
      (
          "九月法主聖君聖誕補運及補財庫",
          "農曆九月初四日 (國曆10/3) 星期日",
          "補運補財庫日",
          "https://longtiangong.github.io/homepage/8Shendan_September.html",
      ),
  ]

  for title, time_info, desc, link in events_data:
    with st.container():
      st.subheader(f"✨ {title}")
      st.markdown(f"🕒 **時間**：{time_info}")
      st.markdown(f"📝 **說明**：{desc}")
      st.markdown(f"👉 **線上報名**：[點擊前往報名專區]({link})")
      st.markdown("---")