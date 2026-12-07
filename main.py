# -*- coding: utf-8 -*-
"""ALU TECH PROFESSIONAL - cross-platform starter (Kivy + SQLite)
Run desktop: python main.py
Default login: admin / change123
"""
import os, sqlite3, hashlib, shutil
from datetime import datetime, date
from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.metrics import dp

APP_NAME = 'ALU TECH PROFESSIONAL'
PRODUCTS = ['آلومینیوم', 'UPVC', 'آهن و فولاد', 'نرده و حفاظ', 'درب', 'پنجره', 'کرکره', 'فرفورژه', 'سایر']
ROLES = ['مدیر', 'مهندس', 'کارمند']


def stamp(): return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
def pw_hash(p): return hashlib.pbkdf2_hmac('sha256', p.encode('utf-8'), b'ALU_TECH_v1', 180000).hex()
def money(x): return '{:,.0f}'.format(float(x or 0))

class Store:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.setup()
    def setup(self):
        sql = [
        '''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)''',
        '''CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT DEFAULT '', address TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL)''',
        '''CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT DEFAULT '', unit TEXT DEFAULT 'عدد', qty REAL NOT NULL DEFAULT 0, buy REAL NOT NULL DEFAULT 0, sell REAL NOT NULL DEFAULT 0, min_qty REAL NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)''',
        '''CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, customer_id INTEGER, customer_name TEXT NOT NULL, product TEXT NOT NULL, description TEXT DEFAULT '', width_mm REAL DEFAULT 0, height_mm REAL DEFAULT 0, quantity REAL NOT NULL, area_m2 REAL NOT NULL, material_cost REAL NOT NULL, labor_cost REAL NOT NULL, other_cost REAL NOT NULL, sale_total REAL NOT NULL, paid REAL NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'ثبت شده', created_at TEXT NOT NULL, FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE SET NULL)''',
        '''CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, amount REAL NOT NULL, note TEXT DEFAULT '', created_at TEXT NOT NULL, FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE)''',
        '''CREATE TABLE IF NOT EXISTS stock_moves(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, kind TEXT NOT NULL, qty REAL NOT NULL, note TEXT DEFAULT '', created_at TEXT NOT NULL, FOREIGN KEY(item_id) REFERENCES inventory(id))''',
        '''CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY, title TEXT NOT NULL, amount REAL NOT NULL, category TEXT DEFAULT '', expense_date TEXT NOT NULL, note TEXT DEFAULT '')'''
        ]
        with self.db:
            for q in sql: self.db.execute(q)
            if not self.db.execute('SELECT id FROM users WHERE username=?', ('admin',)).fetchone():
                self.db.execute('INSERT INTO users(username,password_hash,role,active,created_at) VALUES(?,?,?,?,?)', ('admin',pw_hash('change123'),'مدیر',1,stamp()))
    def rows(self, q, p=()): return self.db.execute(q,p).fetchall()
    def run(self, q, p=()):
        with self.db:
            cur=self.db.execute(q,p); return cur.lastrowid
    def close(self): self.db.close()

class FormPage(BoxLayout):
    def __init__(self, title, fields, save_fn, list_fn=None, **kw):
        super().__init__(orientation='vertical', spacing=dp(7), padding=dp(10), **kw)
        self.add_widget(Label(text=title, size_hint_y=None, height=dp(38), bold=True, color=(.12,.18,.22,1)))
        self.inputs={}
        grid=GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        for key,label in fields:
            grid.add_widget(Label(text=label, size_hint_y=None, height=dp(42), color=(.15,.2,.24,1)))
            ti=TextInput(multiline=False, size_hint_y=None, height=dp(42), halign='right')
            self.inputs[key]=ti; grid.add_widget(ti)
        self.add_widget(grid)
        b=Button(text='ثبت اطلاعات', size_hint_y=None, height=dp(45), background_normal='', background_color=(.25,.42,.49,1))
        b.bind(on_release=lambda *_: save_fn(self.values()))
        self.add_widget(b)
        self.status=Label(text='', size_hint_y=None, height=dp(32), color=(.1,.35,.2,1))
        self.add_widget(self.status)
        if list_fn:
            refresh=Button(text='به‌روزرسانی فهرست', size_hint_y=None, height=dp(40))
            refresh.bind(on_release=lambda *_: self.show_list(list_fn()))
            self.add_widget(refresh)
            self.listbox=Label(text='', halign='right', valign='top', size_hint_y=None, color=(.12,.18,.22,1))
            self.listbox.bind(texture_size=lambda w,s: setattr(w,'height',s[1]+dp(12)))
            sc=ScrollView(); sc.add_widget(self.listbox); self.add_widget(sc)
            self.show_list(list_fn())
    def values(self): return {k:v.text.strip() for k,v in self.inputs.items()}
    def show_list(self, text): self.listbox.text=text
    def clear(self):
        for v in self.inputs.values(): v.text=''

class AluTechApp(App):
    def build(self):
        self.title=APP_NAME
        Window.clearcolor=(.94,.96,.97,1)
        self.store=Store(os.path.join(self.user_data_dir,'alu_tech.db'))
        self.sm=ScreenManager()
        self.login_screen=Screen(name='login'); self.sm.add_widget(self.login_screen)
        self.make_login()
        return self.sm
    def popup(self, title, message):
        box=BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=str(message), halign='center'))
        btn=Button(text='باشه', size_hint_y=None, height=dp(42)); box.add_widget(btn)
        pop=Popup(title=title, content=box, size_hint=(.88,.42)); btn.bind(on_release=pop.dismiss); pop.open()
    def make_login(self):
        box=BoxLayout(orientation='vertical', padding=dp(24), spacing=dp(12))
        box.add_widget(Label(text=APP_NAME, font_size='22sp', bold=True, color=(.12,.18,.22,1), size_hint_y=None, height=dp(65)))
        self.login_user=TextInput(text='admin', hint_text='نام کاربری', multiline=False, halign='center', size_hint_y=None, height=dp(48))
        self.login_pass=TextInput(hint_text='رمز عبور', password=True, multiline=False, halign='center', size_hint_y=None, height=dp(48))
        box.add_widget(self.login_user); box.add_widget(self.login_pass)
        b=Button(text='ورود به برنامه', size_hint_y=None, height=dp(48)); b.bind(on_release=lambda *_: self.login()); box.add_widget(b)
        box.add_widget(Label(text='ورود اولیه: admin / change123', color=(.3,.35,.38,1)))
        self.login_screen.add_widget(box)
    def login(self):
        row=self.store.rows('SELECT * FROM users WHERE username=? AND active=1',(self.login_user.text.strip(),))
        if row and row[0]['password_hash']==pw_hash(self.login_pass.text):
            self.user=dict(row[0]); self.make_home()
        else: self.popup('ورود ناموفق','نام کاربری یا رمز عبور اشتباه است.')
    def make_home(self):
        if self.sm.has_screen('home'): self.sm.remove_widget(self.sm.get_screen('home'))
        s=Screen(name='home'); root=BoxLayout(orientation='vertical', spacing=dp(5), padding=dp(7))
        top=BoxLayout(size_hint_y=None,height=dp(44)); top.add_widget(Label(text=APP_NAME,bold=True,color=(.12,.18,.22,1))); top.add_widget(Label(text=self.user['username']+' | '+self.user['role'],color=(.2,.25,.28,1))); root.add_widget(top)
        nav=GridLayout(cols=3,size_hint_y=None,height=dp(104),spacing=dp(4))
        pages=[('داشبورد',self.dashboard),('مشتریان',self.customers),('انبار',self.inventory),('سفارش‌ها',self.orders),('محاسبات',self.calculator),('هزینه‌ها',self.expenses),('سود و زیان',self.finance),('کاربران',self.users),('پشتیبان',self.backup)]
        for title,fn in pages:
            bt=Button(text=title); bt.bind(on_release=lambda _,f=fn:f()); nav.add_widget(bt)
        root.add_widget(nav)
        self.content=BoxLayout(orientation='vertical'); root.add_widget(self.content)
        s.add_widget(root); self.sm.add_widget(s); self.sm.current='home'; self.dashboard()
    def page(self, title, fields, save, listing=None):
        self.content.clear_widgets(); self.content.add_widget(FormPage(title,fields,save,listing))
    def dashboard(self):
        r=self.store.rows("SELECT COUNT(*) n,COALESCE(SUM(sale_total),0) sales,COALESCE(SUM(material_cost+labor_cost+other_cost),0) costs,COALESCE(SUM(paid),0) paid FROM orders WHERE status!='لغو شده'")[0]
        c=self.store.rows('SELECT COUNT(*) n FROM customers')[0]['n']; e=self.store.rows('SELECT COALESCE(SUM(amount),0) n FROM expenses')[0]['n']
        txt='تعداد سفارش‌ها: {}\nتعداد مشتریان: {}\nفروش ثبت‌شده: {} تومان\nهزینه مستقیم سفارش‌ها: {} تومان\nهزینه‌های عمومی: {} تومان\nسود تقریبی: {} تومان\nدریافتی: {} تومان\nمطالبات: {} تومان'.format(r['n'],c,money(r['sales']),money(r['costs']),money(e),money(r['sales']-r['costs']-e),money(r['paid']),money(r['sales']-r['paid']))
        self.content.clear_widgets(); self.content.add_widget(Label(text=txt, halign='right', valign='middle', color=(.12,.18,.22,1), font_size='17sp'))
    def customers(self):
        def save(v):
            if not v['name']: return self.popup('خطا','نام مشتری الزامی است.')
            self.store.run('INSERT INTO customers(name,phone,address,notes,created_at) VALUES(?,?,?,?,?)',(v['name'],v['phone'],v['address'],v['notes'],stamp())); self.popup('ثبت شد','مشتری ذخیره شد.')
        self.page('مدیریت مشتریان',[('name','نام مشتری'),('phone','تلفن'),('address','نشانی'),('notes','توضیحات')],save,lambda:'\n'.join('{} | {} | {}'.format(r['id'],r['name'],r['phone']) for r in self.store.rows('SELECT * FROM customers ORDER BY id DESC')) or 'هنوز مشتری ثبت نشده است.')
    def inventory(self):
        def save(v):
            try:
                q,b,s,m=[float(v[k] or 0) for k in ('qty','buy','sell','min')]
                if not v['name'] or min(q,b,s,m)<0: raise ValueError()
                self.store.run('INSERT INTO inventory(name,category,unit,qty,buy,sell,min_qty,updated_at) VALUES(?,?,?,?,?,?,?,?)',(v['name'],v['category'],v['unit'] or 'عدد',q,b,s,m,stamp())); self.popup('ثبت شد','کالا به انبار اضافه شد.')
            except: self.popup('خطا','نام کالا و مقادیر عددیِ غیرمنفی وارد کنید.')
        self.page('مدیریت انبار',[('name','نام کالا/پروفیل'),('category','دسته'),('unit','واحد'),('qty','موجودی'),('buy','قیمت خرید واحد'),('sell','قیمت فروش واحد'),('min','حد هشدار')],save,lambda:'\n'.join('{} | {} | موجودی: {} {}'.format(r['id'],r['name'],r['qty'],r['unit']) for r in self.store.rows('SELECT * FROM inventory ORDER BY id DESC')) or 'انبار خالی است.')
    def orders(self):
        def save(v):
            try:
                cid=int(v['customer_id']); c=self.store.rows('SELECT name FROM customers WHERE id=?',(cid,))
                if not c: raise ValueError('شناسه مشتری پیدا نشد.')
                w,h,q=[float(v[k] or 0) for k in ('width','height','qty')]; mat,lab,other,sale,paid=[float(v[k] or 0) for k in ('material','labor','other','sale','paid')]
                if min(w,h,mat,lab,other,sale,paid)<0 or q<=0 or paid>sale: raise ValueError('مقادیر نامعتبر است؛ پیش‌پرداخت نباید از فروش بیشتر باشد.')
                area=(w/1000)*(h/1000)*q
                self.store.run('INSERT INTO orders(customer_id,customer_name,product,description,width_mm,height_mm,quantity,area_m2,material_cost,labor_cost,other_cost,sale_total,paid,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(cid,c[0]['name'],v['product'] or PRODUCTS[0],v['desc'],w,h,q,area,mat,lab,other,sale,paid,'ثبت شده',stamp()))
                self.popup('ثبت شد','سفارش ذخیره شد. مساحت کل: {:.3f} مترمربع'.format(area))
            except Exception as ex: self.popup('خطا',str(ex) or 'اطلاعات سفارش را بررسی کنید.')
        self.page('ثبت سفارش',[('customer_id','کد مشتری'),('product','نوع محصول (نام)'),('width','عرض mm'),('height','ارتفاع mm'),('qty','تعداد'),('material','هزینه مواد'),('labor','اجرت'),('other','هزینه دیگر'),('sale','مبلغ فروش کل'),('paid','پیش‌پرداخت'),('desc','شرح')],save,lambda:'\n'.join('{} | {} | {} | فروش {} | مانده {}'.format(r['id'],r['customer_name'],r['product'],money(r['sale_total']),money(r['sale_total']-r['paid'])) for r in self.store.rows("SELECT * FROM orders WHERE status!='لغو شده' ORDER BY id DESC")) or 'سفارشی ثبت نشده است.')
    def calculator(self):
        def save(v):
            try:
                w,h,q,p=[float(v[k] or 0) for k in ('w','h','q','price')]
                if min(w,h,p)<0 or q<=0: raise ValueError()
                a=w*h/1000000; total=a*q; peri=2*(w+h)/1000
                self.popup('نتیجه','مساحت هر واحد: {:.3f} m²\nمساحت کل: {:.3f} m²\nمحیط هر واحد: {:.3f} m\nبرآورد مبلغ: {} تومان'.format(a,total,peri,money(total*p)))
            except: self.popup('خطا','ابعاد و قیمت باید عدد نامنفی و تعداد مثبت باشد.')
        self.page('ماشین‌حساب عمومی',[('w','عرض mm'),('h','ارتفاع mm'),('q','تعداد'),('price','قیمت هر مترمربع')],save)
    def expenses(self):
        def save(v):
            try:
                a=float(v['amount']); d=v['date'] or date.today().isoformat(); datetime.strptime(d,'%Y-%m-%d')
                if not v['title'] or a<=0: raise ValueError()
                self.store.run('INSERT INTO expenses(title,amount,category,expense_date,note) VALUES(?,?,?,?,?)',(v['title'],a,v['category'],d,v['note'])); self.popup('ثبت شد','هزینه ثبت شد.')
            except: self.popup('خطا','عنوان، مبلغ مثبت و تاریخ با قالب YYYY-MM-DD وارد کنید.')
        self.page('ثبت هزینه عمومی',[('title','عنوان'),('amount','مبلغ تومان'),('category','دسته'),('date','تاریخ YYYY-MM-DD'),('note','توضیحات')],save,lambda:'\n'.join('{} | {} | {} تومان'.format(r['id'],r['title'],money(r['amount'])) for r in self.store.rows('SELECT * FROM expenses ORDER BY id DESC')) or 'هزینه‌ای ثبت نشده است.')
    def finance(self):
        self.content.clear_widgets(); r=self.store.rows("SELECT COALESCE(SUM(sale_total),0) sales,COALESCE(SUM(material_cost+labor_cost+other_cost),0) costs,COALESCE(SUM(paid),0) paid FROM orders WHERE status!='لغو شده'")[0]; e=self.store.rows('SELECT COALESCE(SUM(amount),0) n FROM expenses')[0]['n']
        self.content.add_widget(Label(text='فروش: {} تومان\nهزینه مستقیم: {} تومان\nهزینه عمومی: {} تومان\nسود/زیان تقریبی: {} تومان\nدریافتی: {} تومان\nمطالبات: {} تومان'.format(money(r['sales']),money(r['costs']),money(e),money(r['sales']-r['costs']-e),money(r['paid']),money(r['sales']-r['paid'])),halign='right',color=(.12,.18,.22,1),font_size='17sp'))
    def users(self):
        if self.user['role']!='مدیر': return self.popup('دسترسی محدود','ساخت کاربر فقط برای مدیر فعال است.')
        def save(v):
            if len(v['username'])<3 or len(v['password'])<8 or v['role'] not in ROLES: return self.popup('خطا','نام کاربری حداقل ۳ و رمز حداقل ۸ نویسه باشد؛ نقش معتبر انتخاب کنید.')
            try: self.store.run('INSERT INTO users(username,password_hash,role,active,created_at) VALUES(?,?,?,?,?)',(v['username'],pw_hash(v['password']),v['role'],1,stamp())); self.popup('انجام شد','کاربر ساخته شد.')
            except sqlite3.IntegrityError: self.popup('خطا','این نام کاربری قبلاً وجود دارد.')
        self.page('ساخت کاربر جدید',[('username','نام کاربری'),('password','رمز عبور'),('role','نقش: مدیر/مهندس/کارمند')],save,lambda:'\n'.join('{} | {} | {}'.format(r['id'],r['username'],r['role']) for r in self.store.rows('SELECT * FROM users')))
    def backup(self):
        if self.user['role']!='مدیر': return self.popup('دسترسی محدود','پشتیبان‌گیری فقط برای مدیر فعال است.')
        target=os.path.join(self.user_data_dir,'alu_tech_backup.db')
        try:
            dest=sqlite3.connect(target); self.store.db.backup(dest); dest.close(); self.popup('پشتیبان‌گیری','نسخه پشتیبان در پوشه داده برنامه ذخیره شد:\n'+target)
        except Exception as e: self.popup('خطا',str(e))
    def on_stop(self): self.store.close()

if __name__ == '__main__': AluTechApp().run()
