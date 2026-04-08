import pymysql
import sys
import os
from datetime import datetime

# 添加Feishu_sync目录到路径中
sys.path.append(os.path.join(os.path.dirname(__file__), 'Feishu_sync'))
from config import MYSQL

def analyze_monthly_hl():
    """分析all_dn表中每个月的数量(HL)合计"""
    try:
        # 连接MySQL服务器
        connection = pymysql.connect(
            host=MYSQL['host'],
            port=MYSQL['port'],
            user=MYSQL['user'],
            password=MYSQL['password'],
            database=MYSQL['database'],
            charset=MYSQL['charset']
        )
        
        print(f"✅ 成功连接到MySQL服务器: {MYSQL['host']}")
        print(f"📊 当前数据库: {MYSQL['database']}")
        print("=" * 80)
        
        with connection.cursor() as cursor:
            # 1. 查看all_dn表的基本信息
            cursor.execute("SELECT COUNT(*) FROM all_dn")
            total_records = cursor.fetchone()[0]
            print(f"📋 all_dn表总记录数: {total_records:,}")
            
            # 2. 查看日期相关字段
            cursor.execute("DESCRIBE all_dn")
            columns = cursor.fetchall()
            date_fields = [col[0] for col in columns if '日期' in col[0] or '月' in col[0] or '年' in col[0]]
            print(f"\n📅 日期相关字段: {', '.join(date_fields)}")
            
            # 3. 查看数量相关字段
            quantity_fields = [col[0] for col in columns if '数量' in col[0] or 'HL' in col[0]]
            print(f"📊 数量相关字段: {', '.join(quantity_fields)}")
            
            print("\n" + "=" * 80)
            
            # 4. 按月份统计数量(HL)
            print("📈 按月份统计数量(HL):")
            print("-" * 60)
            
            # 按订单月份统计数量(HL)
            print("📈 按订单月份统计数量(HL):")
            print("-" * 60)
            
            try:
                cursor.execute("""
                    SELECT 
                        CONCAT(`订单日期(年)`, '-', LPAD(`订单日期(月)`, 2, '0')) as 月份,
                        SUM(CAST(COALESCE(`数量(HL)`, '0') AS DECIMAL(15,2))) as HL合计,
                        COUNT(*) as 记录数
                    FROM all_dn
                    WHERE `订单日期(年)` IS NOT NULL AND `订单日期(月)` IS NOT NULL
                    GROUP BY `订单日期(年)`, `订单日期(月)`
                    ORDER BY 月份
                """)
                
                results = cursor.fetchall()
                if results:
                    total_hl = 0
                    for month, hl_sum, count in results:
                        print(f"  {month}: {hl_sum:,.2f} HL ({count:,} 条记录)")
                        total_hl += hl_sum
                    print(f"  总计: {total_hl:,.2f} HL")
                else:
                    print("  (无数据)")
            except Exception as e:
                print(f"  查询失败: {str(e)}")
            
            print("\n" + "=" * 80)
            
            # 5. 按品牌和大区统计
            print("🏢 按品牌和大区统计HL:")
            print("-" * 80)
            
            try:
                cursor.execute("""
                    SELECT 
                        `品牌`,
                        `大区`,
                        SUM(CAST(COALESCE(`数量(HL)`, '0') AS DECIMAL(15,2))) as HL合计,
                        COUNT(*) as 记录数
                    FROM all_dn
                    WHERE `品牌` IS NOT NULL AND `大区` IS NOT NULL
                    GROUP BY `品牌`, `大区`
                    ORDER BY HL合计 DESC
                    LIMIT 20
                """)
                
                results = cursor.fetchall()
                if results:
                    for brand, region, hl_sum, count in results:
                        print(f"  {品牌} - {大区}: {hl_sum:,.2f} HL ({count:,} 条记录)")
                else:
                    print("  (无数据)")
            except Exception as e:
                print(f"  查询失败: {str(e)}")
            
            print("\n" + "=" * 80)
            
            # 6. 按产品类型统计
            print("🍺 按产品类型统计HL:")
            print("-" * 80)
            
            try:
                cursor.execute("""
                    SELECT 
                        `产品名称`,
                        SUM(CAST(COALESCE(`数量(HL)`, '0') AS DECIMAL(15,2))) as HL合计,
                        COUNT(*) as 记录数
                    FROM all_dn
                    WHERE `产品名称` IS NOT NULL
                    GROUP BY `产品名称`
                    ORDER BY HL合计 DESC
                    LIMIT 15
                """)
                
                results = cursor.fetchall()
                if results:
                    for product, hl_sum, count in results:
                        print(f"  {产品名称}: {hl_sum:,.2f} HL ({count:,} 条记录)")
                else:
                    print("  (无数据)")
            except Exception as e:
                print(f"  查询失败: {str(e)}")
            
            print("\n" + "=" * 80)
            
            # 7. 查看最新和最早的数据日期
            print("📅 数据时间范围:")
            print("-" * 40)
            
            try:
                cursor.execute("""
                    SELECT 
                        MIN(CONCAT(`录单日期(年)`, '-', LPAD(`录单日期(月)`, 2, '0'), '-', LPAD(`录单日期(日)`, 2, '0'))) as 最早日期,
                        MAX(CONCAT(`录单日期(年)`, '-', LPAD(`录单日期(月)`, 2, '0'), '-', LPAD(`录单日期(日)`, 2, '0'))) as 最新日期
                    FROM all_dn
                    WHERE `录单日期(年)` IS NOT NULL AND `录单日期(月)` IS NOT NULL AND `录单日期(日)` IS NOT NULL
                """)
                
                result = cursor.fetchone()
                if result and result[0] and result[1]:
                    print(f"  最早日期: {result[0]}")
                    print(f"  最新日期: {result[1]}")
                else:
                    print("  (无有效日期数据)")
            except Exception as e:
                print(f"  查询失败: {str(e)}")
            
    except Exception as e:
        print(f"❌ 连接或查询失败: {str(e)}")
    finally:
        if 'connection' in locals():
            connection.close()
            print("\n🔌 数据库连接已关闭")

if __name__ == "__main__":
    analyze_monthly_hl()