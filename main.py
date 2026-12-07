import os
import sqlite3
import csv
from datetime import datetime

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_AR_SUPPORT = True
except Exception:
    HAS_AR_SUPPORT = False

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.core.window import Window

__version__ = "1.0.0"
DB_NAME = "agricycle_mobile.db"


def find_arabic_font():
    candidates = [
        "Cairo-Regular.ttf",
        "Amiri-Regular.ttf",
        "arial.ttf",
        "/system/fonts/NotoSansArabic-Regular.ttf",
        "/system/fonts/NotoNaskhArabic-Regular.ttf",
        "/system/fonts/DroidSansArabic.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return "Roboto"


AR_FONT = find_arabic_font()


def ar(text):
    if text is None:
        return ""
    s = str(text)
    if not HAS_AR_SUPPORT:
        return s
    try:
        reshaped = arabic_reshaper.reshape(s)
        return get_display(reshaped)
    except Exception:
        return s


class ArSpinnerOption(SpinnerOption):
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", AR_FONT)
        super().__init__(**kwargs)


class ArSpinner(Spinner):
    def __init__(self, raw_values=None, **kwargs):
        kwargs.setdefault("font_name", AR_FONT)
        kwargs.setdefault("option_cls", ArSpinnerOption)
        self.raw_map = {}
        display_vals = []
        if raw_values:
            for rv in raw_values:
                dv = ar(rv)
                self.raw_map[dv] = rv
                display_vals.append(dv)
            kwargs["values"] = display_vals
            if "text" in kwargs:
                kwargs["text"] = ar(kwargs["text"])
        super().__init__(**kwargs)

    @property
    def raw_text(self):
        return self.raw_map.get(self.text, self.text)


WASTE_DATA = {
    "قش الأرز": {"price": 1200, "use": "الأعلاف الفائقة والبيوجاز", "import_alt": 2000},
    "حطب الذرة": {"price": 950, "use": "إنتاج السماد العضوي", "import_alt": 1600},
    "قشور الموالح": {"price": 1800, "use": "استخلاص البكتين (الأدوية)", "import_alt": 3000},
    "نواتج النخيل": {"price": 1100, "use": "الفحم النباتي والأطباق الحيوية", "import_alt": 1850},
}

FACTORIES_BY_GOV = {
    "الفيوم": "مصنع النيل للأعلاف والأسمدة العضوية - كوم أوشيم",
    "البحيرة": "شركة الدلتا لتدوير المخلفات الزراعية - النوبارية",
    "الشرقية": "المصرية للأسمدة الحيوية والأعلاف - العاشر من رمضان",
    "الدقهلية": "مصنع المنصورة للطاقة الحيوية والبيوجاز - جمصة",
    "المنيا": "مصنع الصعيد للمدخلات الزراعية المستدامة - المنيا الجديدة",
    "الجيزة": "مجمع 6 أكتوبر للصناعات التحويلية والكتلة الحيوية",
    "كفر الشيخ": "شركة شمال الدلتا لتصنيع الأعلاف غير التقليدية",
}

PACKAGES = {
    "الباقة الأساسية (1,500 ج.م / شهر)": {"fee": 1500, "rate": 0.08},
    "الباقة المتقدمة (4,000 ج.م / شهر)": {"fee": 4000, "rate": 0.05},
}


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            governorate TEXT NOT NULL,
            waste_type TEXT NOT NULL,
            tons REAL NOT NULL,
            unit_price REAL NOT NULL,
            total_value REAL NOT NULL,
            nearest_factory TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("SELECT COUNT(*) FROM offers")
    if cur.fetchone()[0] == 0:
        samples = [
            ("الحاج محمود عبد الرحمن", "01012345678", "الفيوم", "قش الأرز", 18.0, 1200, 21600,
             FACTORIES_BY_GOV["الفيوم"], "متاح للتوريد", "2026-12-05 10:30"),
            ("م. سامي السيد", "01123456789", "الشرقية", "قشور الموالح", 12.0, 1800, 21600,
             FACTORIES_BY_GOV["الشرقية"], "متاح للتوريد", "2026-12-06 14:15"),
            ("عبد الله حسن", "01234567890", "البحيرة", "حطب الذرة", 25.0, 950, 23750,
             FACTORIES_BY_GOV["البحيرة"], "تم التعاقد", "2026-12-06 16:40"),
        ]
        cur.executemany("""
            INSERT INTO offers (
                farmer_name, phone, governorate, waste_type, tons, unit_price,
                total_value, nearest_factory, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, samples)
    conn.commit()
    conn.close()


def show_popup(title, msg):
    box = BoxLayout(orientation="vertical", padding=15, spacing=10)
    lbl = Label(text=ar(msg), font_name=AR_FONT, halign="center", valign="middle")
    lbl.bind(size=lbl.setter("text_size"))
    btn = Button(text=ar("موافق"), font_name=AR_FONT, size_hint_y=None, height=44)
    popup = Popup(title=ar(title), title_font=AR_FONT, content=box, size_hint=(0.85, 0.4))
    btn.bind(on_press=popup.dismiss)
    box.add_widget(lbl)
    box.add_widget(btn)
    popup.open()


class AgriCycleMobileApp(App):
    def build(self):
        Window.clearcolor = (0.95, 0.97, 0.96, 1)
        init_db()

        root = BoxLayout(orientation="vertical", padding=8, spacing=8)

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=64, padding=6)
        title_lbl = Label(text=ar("AgriCycle — منصة ربط المزارع بالمصانع"), font_name=AR_FONT, bold=True, color=(0.1, 0.37, 0.13, 1))
        sub_lbl = Label(text=ar("توفير 40% للمصانع • الدفع نقداً عند الاستلام (COD)"), font_name=AR_FONT, color=(0.55, 0.32, 0.04, 1))
        header.add_widget(title_lbl)
        header.add_widget(sub_lbl)
        root.add_widget(header)

        self.kpi_lbl = Label(text="", font_name=AR_FONT, size_hint_y=None, height=44, halign="center", color=(0.12, 0.16, 0.22, 1))
        self.kpi_lbl.bind(size=self.kpi_lbl.setter("text_size"))
        root.add_widget(self.kpi_lbl)

        tabs = TabbedPanel(do_default_tab=False)

        t_farmer = TabbedPanelItem(text=ar("المزارع"), font_name=AR_FONT)
        t_farmer.add_widget(self._build_farmer_view())
        tabs.add_widget(t_farmer)

        t_factory = TabbedPanelItem(text=ar("المصنع"), font_name=AR_FONT)
        t_factory.add_widget(self._build_factory_view())
        tabs.add_widget(t_factory)

        t_biz = TabbedPanelItem(text=ar("الربح والبورصة"), font_name=AR_FONT)
        t_biz.add_widget(self._build_business_view())
        tabs.add_widget(t_biz)

        root.add_widget(tabs)
        self.refresh_kpis()
        return root

    def _build_farmer_view(self):
        layout = BoxLayout(orientation="vertical", padding=10, spacing=8)

        self.in_name = TextInput(hint_text=ar("اسم المزارع"), font_name=AR_FONT, multiline=False, halign="right", size_hint_y=None, height=42)
        self.in_phone = TextInput(hint_text=ar("رقم الهاتف"), font_name=AR_FONT, multiline=False, input_filter="int", halign="right", size_hint_y=None, height=42)
        self.sp_gov = ArSpinner(text="الفيوم", raw_values=list(FACTORIES_BY_GOV.keys()), size_hint_y=None, height=42)
        self.sp_waste = ArSpinner(text="قش الأرز", raw_values=list(WASTE_DATA.keys()), size_hint_y=None, height=42)
        self.in_tons = TextInput(text="10", hint_text=ar("الكمية بالطن"), font_name=AR_FONT, multiline=False, input_filter="float", halign="center", size_hint_y=None, height=42)

        self.calc_lbl = Label(text="", font_name=AR_FONT, halign="right", valign="middle", color=(0.1, 0.37, 0.13, 1))
        self.calc_lbl.bind(size=self.calc_lbl.setter("text_size"))

        for w in (self.in_name, self.in_phone, self.sp_gov, self.sp_waste, self.in_tons):
            layout.add_widget(w)

        self.sp_gov.bind(text=lambda *_: self.update_farmer_preview())
        self.sp_waste.bind(text=lambda *_: self.update_farmer_preview())
        self.in_tons.bind(text=lambda *_: self.update_farmer_preview())

        layout.add_widget(self.calc_lbl)

        btn_save = Button(text=ar("نشر العرض وربطه بأقرب مصنع"), font_name=AR_FONT, size_hint_y=None, height=48, background_color=(0.11, 0.37, 0.13, 1))
        btn_save.bind(on_press=self.save_offer)
        layout.add_widget(btn_save)

        self.update_farmer_preview()
        return layout

    def update_farmer_preview(self):
        gov = self.sp_gov.raw_text
        waste = self.sp_waste.raw_text
        try:
            tons = float(self.in_tons.text) if self.in_tons.text else 0.0
        except ValueError:
            tons = 0.0
        info = WASTE_DATA[waste]
        total = tons * info["price"]
        factory = FACTORIES_BY_GOV[gov]
        lines = [
            ar(f"سعر الطن: {info['price']:,} ج.م | المستحق (COD): {total:,.0f} ج.م"),
            ar(f"الاستخدام: {info['use']}"),
            ar(f"أقرب مصنع: {factory}"),
        ]
        self.calc_lbl.text = "\n".join(lines)

    def save_offer(self, *_):
        name = self.in_name.text.strip()
        phone = self.in_phone.text.strip()
        gov = self.sp_gov.raw_text
        waste = self.sp_waste.raw_text
        try:
            tons = float(self.in_tons.text)
            if tons <= 0:
                raise ValueError
        except ValueError:
            show_popup("تنبيه", "أدخل كمية صحيحة بالأطنان أكبر من صفر.")
            return

        if not name or not phone:
            show_popup("تنبيه", "من فضلك أدخل اسم المزارع ورقم الهاتف.")
            return

        price = WASTE_DATA[waste]["price"]
        total = tons * price
        factory = FACTORIES_BY_GOV[gov]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO offers (
                farmer_name, phone, governorate, waste_type, tons, unit_price,
                total_value, nearest_factory, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, phone, gov, waste, tons, price, total, factory, "متاح للتوريد", now_str))
        conn.commit()
        conn.close()

        self.in_name.text = ""
        self.in_phone.text = ""
        self.refresh_kpis()
        self.load_factory_offers()
        show_popup("تم الحفظ", f"تم تسجيل العرض ({tons:g} طن {waste}) بقيمة {total:,.0f} ج.م.")

    def _build_factory_view(self):
        layout = BoxLayout(orientation="vertical", padding=8, spacing=6)

        filter_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=42, spacing=6)
        self.sp_filter_gov = ArSpinner(text="الكل", raw_values=["الكل"] + list(FACTORIES_BY_GOV.keys()))
        btn_filter = Button(text=ar("تحديث"), font_name=AR_FONT, size_hint_x=0.45)
        btn_csv = Button(text=ar("تصدير CSV"), font_name=AR_FONT, size_hint_x=0.45)
        btn_filter.bind(on_press=lambda *_: self.load_factory_offers())
        btn_csv.bind(on_press=self.export_csv)
        filter_bar.add_widget(self.sp_filter_gov)
        filter_bar.add_widget(btn_filter)
        filter_bar.add_widget(btn_csv)
        layout.add_widget(filter_bar)

        scroll = ScrollView()
        self.offers_list_box = GridLayout(cols=1, spacing=8, size_hint_y=None)
        self.offers_list_box.bind(minimum_height=self.offers_list_box.setter("height"))
        scroll.add_widget(self.offers_list_box)
        layout.add_widget(scroll)

        self.load_factory_offers()
        return layout

    def load_factory_offers(self):
        self.offers_list_box.clear_widgets()
        gov_f = self.sp_filter_gov.raw_text if hasattr(self, "sp_filter_gov") else "الكل"

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        if gov_f == "الكل":
            cur.execute("SELECT id, farmer_name, governorate, waste_type, tons, total_value, nearest_factory, status FROM offers ORDER BY id DESC")
        else:
            cur.execute("SELECT id, farmer_name, governorate, waste_type, tons, total_value, nearest_factory, status FROM offers WHERE governorate=? ORDER BY id DESC", (gov_f,))
        rows = cur.fetchall()
        conn.close()

        for oid, farmer, gov, waste, tons, total, factory, status in rows:
            card = BoxLayout(orientation="vertical", size_hint_y=None, height=104, padding=6)
            txt = "\n".join([
                ar(f"#{oid} | {farmer} ({gov}) — {tons:g} طن {waste}"),
                ar(f"الإجمالي: {total:,.0f} ج.م | الحالة: {status}"),
                ar(factory),
            ])
            info_lbl = Label(text=txt, font_name=AR_FONT, halign="right", color=(0.12, 0.16, 0.22, 1))
            info_lbl.bind(size=info_lbl.setter("text_size"))
            card.add_widget(info_lbl)

            if status != "تم التعاقد":
                btn_deal = Button(text=ar("تأكيد التعاقد (COD)"), font_name=AR_FONT, size_hint_y=None, height=34, background_color=(0.85, 0.47, 0.02, 1))
                btn_deal.bind(on_press=lambda _, offer_id=oid: self.mark_contracted(offer_id))
                card.add_widget(btn_deal)

            self.offers_list_box.add_widget(card)

    def mark_contracted(self, offer_id):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("UPDATE offers SET status='تم التعاقد' WHERE id=?", (offer_id,))
        conn.commit()
        conn.close()
        self.load_factory_offers()
        show_popup("تم التعاقد", f"تم تأكيد التعاقد على العرض رقم #{offer_id}.")

    def export_csv(self, *_):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT * FROM offers ORDER BY id DESC")
        rows = cur.fetchall()
        headers = [d[0] for d in cur.description]
        conn.close()

        out_file = "agricycle_mobile_offers.csv"
        with open(out_file, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)
        show_popup("تم التصدير", f"تم حفظ الملف: {out_file}")

    def _build_business_view(self):
        layout = BoxLayout(orientation="vertical", padding=10, spacing=8)
        self.sp_pkg = ArSpinner(text=list(PACKAGES.keys())[0], raw_values=list(PACKAGES.keys()), size_hint_y=None, height=42)
        self.in_sim_tons = TextInput(text="100", hint_text=ar("الكمية بالطن"), font_name=AR_FONT, multiline=False, input_filter="float", halign="center", size_hint_y=None, height=42)
        self.biz_lbl = Label(text="", font_name=AR_FONT, halign="right", color=(0.1, 0.37, 0.13, 1))
        self.biz_lbl.bind(size=self.biz_lbl.setter("text_size"))

        self.sp_pkg.bind(text=lambda *_: self.update_biz_sim())
        self.in_sim_tons.bind(text=lambda *_: self.update_biz_sim())

        layout.add_widget(self.sp_pkg)
        layout.add_widget(self.in_sim_tons)
        layout.add_widget(self.biz_lbl)
        self.update_biz_sim()
        return layout

    def update_biz_sim(self):
        pkg = PACKAGES[self.sp_pkg.raw_text]
        try:
            tons = float(self.in_sim_tons.text) if self.in_sim_tons.text else 0.0
        except ValueError:
            tons = 0.0
        deal_val = tons * 1200
        comm = deal_val * pkg["rate"]
        total_rev = pkg["fee"] + comm
        lines = [
            ar(f"قيمة التوريد (تقديري 1,200 ج.م/طن): {deal_val:,.0f} ج.م"),
            ar(f"عمولة المنصة ({int(pkg['rate']*100)}%): {comm:,.0f} ج.م"),
            ar(f"إجمالي دخل الباقة الشهري: {total_rev:,.0f} ج.م"),
        ]
        self.biz_lbl.text = "\n".join(lines)

    def refresh_kpis(self):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*), COALESCE(SUM(tons), 0), COALESCE(SUM(total_value), 0) FROM offers")
        count, tons, total_val = cur.fetchone()
        conn.close()
        savings = total_val * 0.40
        self.kpi_lbl.text = ar(f"العروض: {count} | الكمية: {tons:,.0f} طن | القيمة: {total_val:,.0f} ج.م | توفير المصانع: {savings:,.0f} ج.م")


if __name__ == "__main__":
    AgriCycleMobileApp().run()
