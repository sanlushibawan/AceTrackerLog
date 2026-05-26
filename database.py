import sqlite3
import os
from datetime import datetime

DB_NAME = "ace_tradelog.db"


def get_db_connection():
    """获取数据库连接（如果文件不存在，SQLite会自动创建）"""
    conn = sqlite3.connect(DB_NAME)
    # 让查询结果可以通过列名访问（比如 row['name']），非常方便
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """初始化数据库：创建所需的5张核心表"""
    # 编写 SQL 建表语句
    sql_create_users = """
                       CREATE TABLE IF NOT EXISTS users \
                       ( \
                           user_id \
                           INTEGER \
                           PRIMARY \
                           KEY \
                           AUTOINCREMENT, \
                           name \
                           TEXT \
                           NOT \
                           NULL, \
                           created_at \
                           TEXT \
                           NOT \
                           NULL
                       );"""

    sql_create_account_status = """
                                CREATE TABLE IF NOT EXISTS account_status \
                                ( \
                                    id \
                                    INTEGER \
                                    PRIMARY \
                                    KEY \
                                    AUTOINCREMENT, \
                                    total_asset \
                                    REAL \
                                    NOT \
                                    NULL, \
                                    total_shares \
                                    REAL \
                                    NOT \
                                    NULL, \
                                    nav \
                                    REAL \
                                    NOT \
                                    NULL, \
                                    updated_at \
                                    TEXT \
                                    NOT \
                                    NULL
                                );"""

    sql_create_user_shares = """
                             CREATE TABLE IF NOT EXISTS user_shares \
                             ( \
                                 user_id \
                                 INTEGER \
                                 PRIMARY \
                                 KEY, \
                                 shares \
                                 REAL \
                                 NOT \
                                 NULL, \
                                 updated_at \
                                 TEXT \
                                 NOT \
                                 NULL, \
                                 FOREIGN \
                                 KEY \
                             ( \
                                 user_id \
                             ) REFERENCES users \
                             ( \
                                 user_id \
                             )
                                 );"""

    sql_create_daily_nav_log = """
                               CREATE TABLE IF NOT EXISTS daily_nav_log \
                               ( \
                                   log_date \
                                   TEXT \
                                   PRIMARY \
                                   KEY, \
                                   total_asset \
                                   REAL \
                                   NOT \
                                   NULL, \
                                   total_shares \
                                   REAL \
                                   NOT \
                                   NULL, \
                                   nav \
                                   REAL \
                                   NOT \
                                   NULL, \
                                   daily_profit \
                                   REAL \
                                   NOT \
                                   NULL
                               );"""

    sql_create_capital_flows = """
                               CREATE TABLE IF NOT EXISTS capital_flows \
                               ( \
                                   flow_id \
                                   INTEGER \
                                   PRIMARY \
                                   KEY \
                                   AUTOINCREMENT, \
                                   user_id \
                                   INTEGER \
                                   NOT \
                                   NULL, \
                                   type \
                                   TEXT \
                                   NOT \
                                   NULL, \
                                   amount \
                                   REAL \
                                   NOT \
                                   NULL, \
                                   nav_at_time \
                                   REAL \
                                   NOT \
                                   NULL, \
                                   shares_changed \
                                   REAL \
                                   NOT \
                                   NULL, \
                                   created_at \
                                   TEXT \
                                   NOT \
                                   NULL, \
                                   FOREIGN \
                                   KEY \
                               ( \
                                   user_id \
                               ) REFERENCES users \
                               ( \
                                   user_id \
                               )
                                   );"""

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 执行建表
        cursor.execute(sql_create_users)
        cursor.execute(sql_create_account_status)
        cursor.execute(sql_create_user_shares)
        cursor.execute(sql_create_daily_nav_log)
        cursor.execute(sql_create_capital_flows)

        # 检查是否是首次初始化，如果是，为 account_status 注入一条初始数据
        cursor.execute("SELECT COUNT(*) FROM account_status")
        if cursor.fetchone()[0] == 0:
            # 初始总资产0，总份额0，净值1.0
            cursor.execute(
                "INSERT INTO account_status (total_asset, total_shares, nav, updated_at) VALUES (?, ?, ?, ?)",
                (0.0, 0.0, 1.0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )

        conn.commit()
        print("💡 ACETradeLog 数据库初始化/检查成功！")
    except sqlite3.Error as e:
        print(f"❌ 数据库初始化失败: {e}")
        conn.rollback()
    finally:
        conn.close()


# ---------------------------------------------------------
# 💡 这里可以继续封装其他的业务数据操作函数（CRUD）
# ---------------------------------------------------------
def add_new_user(name):
    """添加新用户的函数示例"""
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        cursor.execute("INSERT INTO users (name, created_at) VALUES (?, ?)", (name, now))
        user_id = cursor.lastrowid
        # 初始化该用户的份额为 0
        cursor.execute("INSERT INTO user_shares (user_id, shares, updated_at) VALUES (?, ?, ?)", (user_id, 0.0, now))
        conn.commit()
        return user_id
    except sqlite3.Error as e:
        print(f"添加用户失败: {e}")
        conn.rollback()
    finally:
        conn.close()