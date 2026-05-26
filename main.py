import os
import sqlite3
from datetime import datetime
import customtkinter as ctk

# 设置界面主题和颜色
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class StockApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("AceTrackerLog v1.3 - 合伙资产智能管理系统")
        self.geometry("1000://750")  # 稍微加宽给多标签页留出空间
        self.minsize(950, 700)

        self.icon_path = "1.ico"

        # 2. 核心：为了兼容 PyInstaller 单文件打包后的临时路径（防止找不到文件崩溃）
        import sys
        if hasattr(sys, '_MEIPASS'):
            self.icon_path = os.path.join(sys._MEIPASS, "1.ico")

        # 3. 如果图标文件确实存在，则绑定到窗口和任务栏
        if os.path.exists(self.icon_path):
            try:
                # 兼容 Win10 / 统信 UOS 的现代窗口图标设置方式
                from PIL import Image
                # 使用 ctk 内部自带的图片组件把 ico 读进来
                self.img_icon = ctk.CTkImage(light_image=Image.open(self.icon_path), size=(32, 32))
                self.iconphoto(False, self.img_icon._light_image)
            except Exception as e:
                # 如果遇到格式问题，降级使用标准 Tkinter 读法，确保绝对不崩溃
                try:
                    self.iconbitmap(self.icon_path)
                except:
                    pass
        # ================================================================================

        self.db_path = "stock_partner.db"
        self.init_database()

        # 使用自适应网格布局
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 创建顶部核心多标签页组件
        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.grid(row=0, column=0, padx=20, pady=15, sticky="nsew")

        # 添加两个标签页
        self.tab_main = self.tabview.add("📊 资产对账与流水")
        self.tab_users = self.tabview.add("👥 合伙人动态管理")

        # 构建各个标签页的内部 UI
        self.build_main_tab()
        self.build_users_tab()

        # 首次加载数据
        self.refresh_all_data()

    # ==================== 1. 数据库基础操作 ====================
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS partners
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           name
                           TEXT
                           UNIQUE,
                           principal
                           REAL
                           DEFAULT
                           0,
                           current_value
                           REAL
                           DEFAULT
                           0
                       )
                       """)
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS transactions
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           date
                           TEXT,
                           partner_name
                           TEXT,
                           type
                           TEXT,
                           amount
                           REAL,
                           remark
                           TEXT
                       )
                       """)
        # 默认初始化两个种子合伙人
        # cursor.execute("INSERT OR IGNORE INTO partners (name, principal, current_value) VALUES ('张三', 0, 0)")
        # cursor.execute("INSERT OR IGNORE INTO partners (name, principal, current_value) VALUES ('李四', 0, 0)")
        conn.commit()
        conn.close()

    def get_all_partners(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, principal, current_value FROM partners ORDER BY id ASC")
        rows = cursor.fetchall()
        conn.close()
        return rows

    # ==================== 2. 标签页 1：资产对账 UI 构建 ====================
    def build_main_tab(self):
        # 配置网格
        self.tab_main.grid_columnconfigure(0, weight=1)
        self.tab_main.grid_columnconfigure(1, weight=2)
        self.tab_main.grid_rowconfigure(1, weight=1)

        # 2.1 顶部大盘资产看板
        self.frame_dash = ctk.CTkFrame(self.tab_main, corner_radius=10)
        self.frame_dash.grid(row=0, column=0, columnspan=2, padx=10, pady=(0, 15), sticky="nsew")

        self.lbl_total_title = ctk.CTkLabel(self.frame_dash, text="当前账户总体合伙市值 (元)",
                                            font=("Microsoft YaHei", 13))
        self.lbl_total_title.pack(pady=(10, 0))

        self.lbl_total_val = ctk.CTkLabel(self.frame_dash, text="￥0.00", font=("Microsoft YaHei", 26, "bold"))
        self.lbl_total_val.pack(pady=(0, 10))

        # 动态人员权益小卡片容器
        self.frame_cards_container = ctk.CTkScrollableFrame(self.frame_dash, height=90, orientation="horizontal",
                                                            fg_color="transparent")
        self.frame_cards_container.pack(fill="x", padx=20, pady=(0, 10))

        # 2.2 左侧控制面板
        self.frame_ctrl = ctk.CTkFrame(self.tab_main, width=280, corner_radius=10)
        self.frame_ctrl.grid(row=1, column=0, padx=(10, 5), pady=(0, 10), sticky="nsew")

        lbl_title = ctk.CTkLabel(self.frame_ctrl, text="日常流水记账", font=("Microsoft YaHei", 15, "bold"))
        lbl_title.pack(pady=10)

        self.lbl_market = ctk.CTkLabel(self.frame_ctrl, text="收盘后登记当日盈亏:",
                                       font=("Microsoft YaHei", 12, "bold"))
        self.lbl_market.pack(anchor="w", padx=20)
        self.entry_profit = ctk.CTkEntry(self.frame_ctrl, placeholder_text="赚输入正数, 亏输入负数")
        self.entry_profit.pack(fill="x", padx=20, pady=5)

        self.btn_update_market = ctk.CTkButton(
            self.frame_ctrl, text="按最新出资比例平摊盈亏", fg_color="#2c6b4e", hover_color="#1e4633",
            command=self.handle_profit_update
        )
        self.btn_update_market.pack(fill="x", padx=20, pady=5)

        line = ctk.CTkLabel(self.frame_ctrl, text="---------------------------------", text_color="gray")
        line.pack(pady=5)

        self.lbl_opt_p = ctk.CTkLabel(self.frame_ctrl, text="选择操作人:", font=("Microsoft YaHei", 12))
        self.lbl_opt_p.pack(anchor="w", padx=20)
        self.combo_partner = ctk.CTkComboBox(self.frame_ctrl, values=[])
        self.combo_partner.pack(fill="x", padx=20, pady=(0, 12))

        self.lbl_opt_type = ctk.CTkLabel(self.frame_ctrl, text="变动类型:", font=("Microsoft YaHei", 12))
        self.lbl_opt_type.pack(anchor="w", padx=20)
        self.combo_type = ctk.CTkComboBox(self.frame_ctrl, values=["增资(入金)", "撤资(出金)"])
        self.combo_type.pack(fill="x", padx=20, pady=(0, 12))

        self.lbl_opt_amt = ctk.CTkLabel(self.frame_ctrl, text="操作金额 (元):", font=("Microsoft YaHei", 12))
        self.lbl_opt_amt.pack(anchor="w", padx=20)
        self.entry_amount = ctk.CTkEntry(self.frame_ctrl, placeholder_text="请输入本金变动金额")
        self.entry_amount.pack(fill="x", padx=20, pady=(0, 12))

        self.btn_submit_trans = ctk.CTkButton(self.frame_ctrl, text="确认登记流水", command=self.handle_transaction)
        self.btn_submit_trans.pack(fill="x", padx=20, pady=5)



        # 2.3 右侧历史账单面板
        self.frame_log = ctk.CTkFrame(self.tab_main, corner_radius=10)
        self.frame_log.grid(row=1, column=1, padx=(5, 10), pady=(0, 10), sticky="nsew")

        lbl_log_title = ctk.CTkLabel(self.frame_log, text="历史流水对账单明细", font=("Microsoft YaHei", 15, "bold"))
        lbl_log_title.pack(pady=10)

        self.scroll_frame = ctk.CTkScrollableFrame(self.frame_log,
                                                   label_text="  发生时间   |   干系人   |   账目类别   |   变动数值明细 ")
        self.scroll_frame.pack(fill="both", expand=True, padx=15, pady=15)

    # ==================== 3. 标签页 2：人员管理 UI 构建 ====================
    def build_users_tab(self):
        self.tab_users.grid_columnconfigure(0, weight=1)
        self.tab_users.grid_columnconfigure(1, weight=1)
        self.tab_users.grid_rowconfigure(0, weight=1)

        # 3.1 左侧：合伙人列表展示与刷新
        self.frame_user_list = ctk.CTkFrame(self.tab_users, corner_radius=10)
        self.frame_user_list.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")

        lbl_list_title = ctk.CTkLabel(self.frame_user_list, text="👥 当前在册合伙人名录",
                                      font=("Microsoft YaHei", 15, "bold"))
        lbl_list_title.pack(pady=15)

        self.scroll_users = ctk.CTkScrollableFrame(self.frame_user_list,
                                                   label_text=" 编号 | 合伙人姓名 | 累计本金投入 | 当前应享权益")
        self.scroll_users.pack(fill="both", expand=True, padx=15, pady=15)

        # 3.2 右侧：人员增删改操作区
        self.frame_user_ops = ctk.CTkFrame(self.tab_users, corner_radius=10)
        self.frame_user_ops.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")

        lbl_ops_title = ctk.CTkLabel(self.frame_user_ops, text="⚙️ 人员架构操作中心",
                                     font=("Microsoft YaHei", 15, "bold"))
        lbl_ops_title.pack(pady=15)

        # 操作1：新增合伙人
        self.lbl_add = ctk.CTkLabel(self.frame_user_ops, text="【新增合伙人入伙】", font=("Microsoft YaHei", 12, "bold"),
                                    text_color="#1f538d")
        self.lbl_add.pack(anchor="w", padx=30, pady=(10, 2))
        self.entry_add_name = ctk.CTkEntry(self.frame_user_ops, placeholder_text="新合伙人姓名")
        self.entry_add_name.pack(fill="x", padx=30, pady=5)
        self.btn_add_user = ctk.CTkButton(self.frame_user_ops, text="确认加入合伙名录", command=self.handle_add_partner)
        self.btn_add_user.pack(fill="x", padx=30, pady=5)

        # 操作2：修改已有合伙人姓名
        self.lbl_mod = ctk.CTkLabel(self.frame_user_ops, text="【更正合伙人姓名】", font=("Microsoft YaHei", 12, "bold"))
        self.lbl_mod.pack(anchor="w", padx=30, pady=(20, 2))
        self.combo_mod_old = ctk.CTkComboBox(self.frame_user_ops, values=[])
        self.combo_mod_old.pack(fill="x", padx=30, pady=5)
        self.entry_mod_new = ctk.CTkEntry(self.frame_user_ops, placeholder_text="修正后的新姓名")
        self.entry_mod_new.pack(fill="x", padx=30, pady=5)
        self.btn_mod_user = ctk.CTkButton(self.frame_user_ops, text="确认变更姓名", fg_color="gray50",
                                          hover_color="gray40", command=self.handle_rename_partner)
        self.btn_mod_user.pack(fill="x", padx=30, pady=5)

        # 操作3：移除/结算合伙人
        self.lbl_del = ctk.CTkLabel(self.frame_user_ops, text="【注销/清退合伙人】", font=("Microsoft YaHei", 12, "bold"),
                                    text_color="#a13d3d")
        self.lbl_del.pack(anchor="w", padx=30, pady=(20, 2))
        self.combo_del = ctk.CTkComboBox(self.frame_user_ops, values=[])
        self.combo_del.pack(fill="x", padx=30, pady=5)
        self.btn_del_user = ctk.CTkButton(self.frame_user_ops, text="清股退伙并清空名录", fg_color="#a13d3d",
                                          hover_color="#782d2d", command=self.handle_delete_partner)
        self.btn_del_user.pack(fill="x", padx=30, pady=5)

    # ==================== 4. 核心数据同步刷新引擎 ====================
    def refresh_all_data(self):
        """核心：动态自适应多人的刷新机制"""
        partners = self.get_all_partners()
        p_names = [p[1] for p in partners]

        # 4.1 动态同步所有下拉选择框
        self.combo_partner.configure(values=p_names)
        self.combo_mod_old.configure(values=p_names)
        self.combo_del.configure(values=p_names)
        if p_names:
            self.combo_partner.set(p_names[0])
            self.combo_mod_old.set(p_names[0])
            self.combo_del.set(p_names[0])

        # 4.2 计算全局动态本金与总权益
        total_principal = sum(p[2] for p in partners)
        total_current_value = sum(p[3] for p in partners)

        # 刷新大盘总市值
        self.lbl_total_val.configure(text=f"￥ {total_current_value:,.2f}")

        # 4.3 动态渲染标签页1顶部的“人员资产小卡片”
        for widget in self.frame_cards_container.winfo_children():
            widget.destroy()

        for p in partners:
            p_id, name, principal, current = p
            ratio = (principal / total_principal * 100) if total_principal > 0 else 0

            card = ctk.CTkFrame(self.frame_cards_container, fg_color=("gray88", "gray22"), width=160, height=75)
            card.pack(side="left", padx=8, pady=2)
            card.pack_propagate(False)

            lbl_n = ctk.CTkLabel(card, text=name, font=("Microsoft YaHei", 12, "bold"))
            lbl_n.pack(pady=(4, 2))
            lbl_d = ctk.CTkLabel(card, text=f"本金:{principal:,.2f}\n现值:{current:,.2f}\n占比:{ratio:.1f}%",
                                 font=("Consolas", 10), justify="center")
            lbl_d.pack()

        # 4.4 动态渲染标签页2的“详细人员列表”
        for widget in self.scroll_users.winfo_children():
            widget.destroy()

        for p in partners:
            p_id, name, principal, current = p
            user_info = f"🆔 {p_id:02d}  |  👤 姓名: {name:<5}  |  📥 本金: {principal:,.2f} 元  |  💰 净权益: {current:,.2f} 元"
            lbl = ctk.CTkLabel(self.scroll_users, text=user_info, anchor="w", font=("Consolas", 12))
            lbl.pack(fill="x", pady=4, padx=5)

        # 4.5 刷新右侧历史账单流水明细
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT date, partner_name, type, amount, remark FROM transactions ORDER BY id DESC")
        logs = cursor.fetchall()
        conn.close()

        for i, log in enumerate(logs):
            # 依然保留你设计完美的 \n 换行结构
            log_text = f"📅 {log[0]} | 👤 {log[1]:<5} | [{log[2]}] | 💰 {log[3]:+,.2f} 元 \n   👉 明细: ({log[4]})"

            # 【核心逻辑】判断奇偶行：i % 2 == 0 为偶数行，否则为奇数行
            # 这里元组的形式 ("浅色模式颜色", "深色模式颜色") 完美适配 Win10 的系统主题切换
            if i % 2 == 0:
                bg_color = ("#eaf2f8", "#2b323d")  # 偶数行：淡淡的灰蓝色 / 深灰蓝色
                radius = 6  # 偶数行卡片给圆角
            else:
                bg_color = None  # 奇数行：透明背景（显示底层自带颜色）
                radius = 0

            lbl = ctk.CTkLabel(
                self.scroll_frame,
                text=log_text,
                anchor="nw",
                justify="left",
                wraplength=700,
                font=("Consolas", 11),

                # 【关键参数】动态注入背景颜色和内边距
                fg_color=bg_color,
                corner_radius=radius,  # 给交替背景加点圆角，看起来不生硬、更现代
            )

            # padx 和 pady 可以稍微调整，让带背景色的行看起来像一个个独立的“账目条”
            lbl.pack(fill="x", pady=4, padx=5, ipady=4)

    # ==================== 5. 核心业务处理逻辑 ====================
    def handle_transaction(self):
        """处理入金、出金"""
        name = self.combo_partner.get()
        trans_type = self.combo_type.get()
        if not name: return
        try:
            amount = float(self.entry_amount.get())
        except ValueError:
            return

        if trans_type == "撤资(出金)":
            amount = -amount

        date_str = datetime.now().strftime("%m-%d %H:%M")

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO transactions (date, partner_name, type, amount, remark) VALUES (?, ?, ?, ?, ?)",
                       (date_str, name, trans_type.split("(")[0], amount, "手动增撤资"))
        cursor.execute(
            "UPDATE partners SET principal = principal + ?, current_value = current_value + ? WHERE name = ?",
            (amount, amount, name))
        conn.commit()
        conn.close()

        self.entry_amount.delete(0, "end")
        self.refresh_all_data()

    def handle_profit_update(self):
        """处理动态多人盈亏切割分摊"""
        try:
            today_profit = float(self.entry_profit.get())
        except ValueError:
            return

        partners = self.get_all_partners()
        total_principal = sum(p[2] for p in partners)
        if total_principal == 0: return
        total_current_value = sum(p[3] for p in partners)

        date_str = datetime.now().strftime("%m-%d %H:%M")
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        remark_parts = []
        # 动态遍历每一个在册人员，按当下的本金占比派发盈亏
        for p in partners:
            p_id, name, principal, current = p
            share = today_profit * (principal / total_principal)
            cursor.execute("UPDATE partners SET current_value = current_value + ? WHERE name = ?", (share, name))
            remark_parts.append(f"{name}:{share:+,.2f}")

        remark_parts.append("本金变化" + str(total_current_value) + "→" + str(total_current_value + today_profit))
        remark_str = " | ".join(remark_parts)
        cursor.execute("INSERT INTO transactions (date, partner_name, type, amount, remark) VALUES (?, ?, ?, ?, ?)",
                       (date_str, "系统", "当日盈亏", today_profit, remark_str))
        conn.commit()
        conn.close()

        self.entry_profit.delete(0, "end")
        self.refresh_all_data()

    # ==================== 6. 人员动态管理逻辑 ====================
    def handle_add_partner(self):
        """新增人员"""
        name = self.entry_add_name.get().strip()
        if not name: return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            # 新人入伙，本金和现值初始化为 0，随后可以通过入金进行配置
            cursor.execute("INSERT INTO partners (name, principal, current_value) VALUES (?, 0, 0)", (name,))
            date_str = datetime.now().strftime("%m-%d %H:%M")
            cursor.execute(
                "INSERT INTO transactions (date, partner_name, type, amount, remark) VALUES (?, ?, '名录变更', 0, '新合伙人入伙登记')",
                (date_str, name))
            conn.commit()
        except sqlite3.IntegrityError:
            pass  # 名字重复不处理
        finally:
            conn.close()

        self.entry_add_name.delete(0, "end")
        self.refresh_all_data()

    def handle_rename_partner(self):
        """更正姓名"""
        old_name = self.combo_mod_old.get()
        new_name = self.entry_mod_new.get().strip()
        if not old_name or not new_name: return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE partners SET name = ? WHERE name = ?", (new_name, old_name))
            cursor.execute("UPDATE transactions SET partner_name = ? WHERE partner_name = ?", (new_name, old_name))
            date_str = datetime.now().strftime("%m-%d %H:%M")
            cursor.execute(
                "INSERT INTO transactions (date, partner_name, type, amount, remark) VALUES (?, ?, '名录变更', 0, ?)",
                (date_str, new_name, f"由原姓名【{old_name}】更名而来"))
            conn.commit()
        except sqlite3.IntegrityError:
            pass
        finally:
            conn.close()

        self.entry_mod_new.delete(0, "end")
        self.refresh_all_data()

    def handle_delete_partner(self):
        """移除人员"""
        name = self.combo_del.get()
        if not name: return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 提取退伙人的清算权益，用于流水记录
        cursor.execute("SELECT current_value FROM partners WHERE name = ?", (name,))
        row = cursor.fetchone()
        final_payout = row[0] if row else 0

        # 从名录中移除
        cursor.execute("DELETE FROM partners WHERE name = ?", (name,))

        date_str = datetime.now().strftime("%m-%d %H:%M")
        cursor.execute(
            "INSERT INTO transactions (date, partner_name, type, amount, remark) VALUES (?, ?, '注销退伙', ?, '清股销户并清退在册名录')",
            (date_str, name, -final_payout))
        conn.commit()
        conn.close()

        self.refresh_all_data()


if __name__ == "__main__":
    try:
        from ctypes import windll

        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    app = StockApp()
    app.mainloop()