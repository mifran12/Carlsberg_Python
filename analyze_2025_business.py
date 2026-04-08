import pymysql
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import sys
import os

# 添加Feishu_sync目录到路径中
sys.path.append(os.path.join(os.path.dirname(__file__), 'Feishu_sync'))
from config import MYSQL

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

def analyze_2025_business():
    """分析2025年O2O生意情况"""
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
            # 1. 检查是否存在view_fact_gmv视图
            print("🔍 检查view_fact_gmv视图是否存在...")
            try:
                cursor.execute("SELECT * FROM view_fact_gmv LIMIT 5")
                columns = [desc[0] for desc in cursor.description]
                print(f"✅ 找到view_fact_gmv视图，包含字段: {', '.join(columns)}")
                
                # 获取2025年数据
                cursor.execute("""
                SELECT * FROM view_fact_gmv 
                WHERE 年份 = '2025年' 
                ORDER BY 年月, 平台
                """)
                results = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(results, columns=columns)
                
                print(f"✅ 从view_fact_gmv获取到{len(df)}条2025年记录")
                
            except Exception as e:
                print(f"❌ view_fact_gmv视图不存在或无法访问: {str(e)}")
                
                # 2. 如果视图不存在，使用O2O表
                print("\n🔍 使用O2O表分析2025年数据...")
                
                # 定义平台表映射
                platform_tables = {
                    '饿了么': 'o2o_gmv_elm',
                    '京东': 'o2o_gmv_jd',
                    '美团': 'o2o_gmv_mt',
                    '淘鲜达': 'o2o_gmv_txd'
                }
                
                all_data = []
                
                for platform, table_name in platform_tables.items():
                    try:
                        # 检查表是否有2025年数据
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE 年份 = '2025年'")
                        count = cursor.fetchone()[0]
                        
                        if count > 0:
                            print(f"✅ 表 {table_name} 包含 {count:,} 条2025年数据")
                            
                            # 检查表结构，确定使用年月还是年份+月份
                            cursor.execute(f"DESCRIBE {table_name}")
                            columns = cursor.fetchall()
                            column_names = [col[0] for col in columns]
                            
                            if '年月' in column_names:
                                # 使用年月字段
                                cursor.execute(f"""
                                SELECT 
                                    年月,
                                    '{platform}' as 平台,
                                    SUM(销量) as 总销量,
                                    SUM(GMV) as 总销售额,
                                    COUNT(DISTINCT 零售商) as 活跃店铺数,
                                    AVG(GMV/销量) as 平均单价
                                FROM {table_name}
                                WHERE 年份 = '2025年'
                                GROUP BY 年月
                                ORDER BY 年月
                                """)
                            else:
                                # 使用年份和月份字段组合
                                cursor.execute(f"""
                                SELECT 
                                    CONCAT(年份, 月份) as 年月,
                                    '{platform}' as 平台,
                                    SUM(销量) as 总销量,
                                    SUM(GMV) as 总销售额,
                                    COUNT(DISTINCT 零售商) as 活跃店铺数,
                                    AVG(GMV/销量) as 平均单价
                                FROM {table_name}
                                WHERE 年份 = '2025年'
                                GROUP BY 年份, 月份
                                ORDER BY 年份, 月份
                                """)
                            
                            results = cursor.fetchall()
                            for result in results:
                                all_data.append(result)
                    except Exception as e:
                        print(f"❌ 处理表 {table_name} 时出错: {str(e)}")
                
                # 转换为DataFrame
                df = pd.DataFrame(all_data, columns=['年月', '平台', '总销量', '总销售额', '活跃店铺数', '平均单价'])
                
                if df.empty:
                    print("❌ 未找到2025年的数据")
                    return
                
                print(f"✅ 从O2O表获取到{len(df)}条2025年记录")
            
            print("\n" + "=" * 80)
            print("📈 开始分析2025年生意情况")
            print("=" * 80)
            
            # 3. 数据清洗和处理
            # 确保数值列为数值类型
            numeric_cols = ['总销量', '总销售额', '活跃店铺数', '平均单价']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            # 显示前几行数据
            print("\n📊 2025年销售数据概览:")
            print(df.head(15))
            
            # 4. 整体销售分析
            print("\n" + "=" * 80)
            print("📊 2025年整体销售分析")
            print("=" * 80)
            
            total_sales = df['总销量'].sum()
            total_amount = df['总销售额'].sum()
            avg_monthly_sales = total_sales / 12
            avg_monthly_amount = total_amount / 12
            
            print(f"📈 2025年总销量: {total_sales:,.0f}")
            print(f"💰 2025年总销售额: {total_amount:,.2f}")
            print(f"📊 月均销量: {avg_monthly_sales:,.0f}")
            print(f"💵 月均销售额: {avg_monthly_amount:,.2f}")
            
            # 5. 按平台分析
            print("\n" + "=" * 80)
            print("🌐 按平台分析")
            print("=" * 80)
            
            platform_summary = df.groupby('平台').agg({
                '总销量': 'sum',
                '总销售额': 'sum',
                '活跃店铺数': 'mean'
            }).round(2)
            platform_summary['销量占比'] = (platform_summary['总销量'] / total_sales * 100).round(2)
            platform_summary['销售额占比'] = (platform_summary['总销售额'] / total_amount * 100).round(2)
            
            print(platform_summary)
            
            # 6. 月度趋势分析
            print("\n" + "=" * 80)
            print("📅 月度趋势分析")
            print("=" * 80)
            
            monthly_summary = df.groupby('年月').agg({
                '总销量': 'sum',
                '总销售额': 'sum',
                '活跃店铺数': 'sum'
            }).round(2)
            
            # 计算环比增长率
            monthly_summary['销量环比'] = monthly_summary['总销量'].pct_change() * 100
            monthly_summary['销售额环比'] = monthly_summary['总销售额'].pct_change() * 100
            
            print(monthly_summary)
            
            # 7. 生成可视化图表
            print("\n" + "=" * 80)
            print("📊 生成可视化图表")
            print("=" * 80)
            
            # 创建图表
            fig, axes = plt.subplots(2, 2, figsize=(15, 12))
            fig.suptitle('2025年O2O生意分析', fontsize=16)
            
            # 7.1 月度销量趋势
            monthly_sales = df.groupby('年月')['总销量'].sum().reset_index()
            axes[0, 0].plot(monthly_sales['年月'], monthly_sales['总销量'], marker='o', linewidth=2)
            axes[0, 0].set_title('月度销量趋势')
            axes[0, 0].set_xlabel('月份')
            axes[0, 0].set_ylabel('销量')
            axes[0, 0].tick_params(axis='x', rotation=45)
            
            # 7.2 平台销量占比
            platform_sales = df.groupby('平台')['总销量'].sum()
            axes[0, 1].pie(platform_sales, labels=platform_sales.index, autopct='%1.1f%%', startangle=90)
            axes[0, 1].set_title('各平台销量占比')
            
            # 7.3 月度销售额趋势
            monthly_amount = df.groupby('年月')['总销售额'].sum().reset_index()
            axes[1, 0].plot(monthly_amount['年月'], monthly_amount['总销售额'], marker='s', color='green', linewidth=2)
            axes[1, 0].set_title('月度销售额趋势')
            axes[1, 0].set_xlabel('月份')
            axes[1, 0].set_ylabel('销售额')
            axes[1, 0].tick_params(axis='x', rotation=45)
            
            # 7.4 平台销售额对比
            platform_amount = df.groupby('平台')['总销售额'].sum().sort_values(ascending=False)
            axes[1, 1].bar(platform_amount.index, platform_amount.values, color=['red', 'blue', 'green', 'orange'])
            axes[1, 1].set_title('各平台销售额对比')
            axes[1, 1].set_xlabel('平台')
            axes[1, 1].set_ylabel('销售额')
            
            plt.tight_layout()
            plt.savefig('2025年O2O生意分析.png', dpi=300, bbox_inches='tight')
            print("✅ 图表已保存为 '2025年O2O生意分析.png'")
            
            # 8. 业务洞察
            print("\n" + "=" * 80)
            print("💡 业务洞察")
            print("=" * 80)
            
            # 找出销量最高和最低的月份
            best_month = monthly_summary['总销量'].idxmax()
            worst_month = monthly_summary['总销量'].idxmin()
            
            print(f"🏆 销量最佳月份: {best_month}, 销量: {monthly_summary.loc[best_month, '总销量']:,.0f}")
            print(f"📉 销量最低月份: {worst_month}, 销量: {monthly_summary.loc[worst_month, '总销量']:,.0f}")
            
            # 找出销量最高的平台
            best_platform = platform_summary['总销量'].idxmax()
            print(f"🥇 销量最高平台: {best_platform}, 销量: {platform_summary.loc[best_platform, '总销量']:,.0f} ({platform_summary.loc[best_platform, '销量占比']:.1f}%)")
            
            # 计算下半年与上半年的对比
            df['上半年'] = df['年月'].apply(lambda x: '上半年' if x in ['2025年01月', '2025年02月', '2025年03月', '2025年04月', '2025年05月', '2025年06月'] else '下半年')
            half_year_comparison = df.groupby('上半年').agg({
                '总销量': 'sum',
                '总销售额': 'sum'
            })
            
            if '上半年' in half_year_comparison.index and '下半年' in half_year_comparison.index:
                h1_sales = half_year_comparison.loc['上半年', '总销量']
                h2_sales = half_year_comparison.loc['下半年', '总销量']
                growth_rate = (h2_sales - h1_sales) / h1_sales * 100
                
                print(f"📊 上半年销量: {h1_sales:,.0f}")
                print(f"📊 下半年销量: {h2_sales:,.0f}")
                print(f"📈 下半年较上半年增长: {growth_rate:.2f}%")
            
            # 9. 保存分析结果
            report = f"""
# 2025年O2O生意分析报告

## 整体销售情况
- 2025年总销量: {total_sales:,.0f}
- 2025年总销售额: {total_amount:,.2f}
- 月均销量: {avg_monthly_sales:,.0f}
- 月均销售额: {avg_monthly_amount:,.2f}

## 按平台分析
{platform_summary.to_string()}

## 月度趋势分析
{monthly_summary.to_string()}

## 业务洞察
- 销量最佳月份: {best_month}, 销量: {monthly_summary.loc[best_month, '总销量']:,.0f}
- 销量最低月份: {worst_month}, 销量: {monthly_summary.loc[worst_month, '总销量']:,.0f}
- 销量最高平台: {best_platform}, 销量: {platform_summary.loc[best_platform, '总销量']:,.0f} ({platform_summary.loc[best_platform, '销量占比']:.1f}%)
"""
            
            if '上半年' in half_year_comparison.index and '下半年' in half_year_comparison.index:
                h1_sales = half_year_comparison.loc['上半年', '总销量']
                h2_sales = half_year_comparison.loc['下半年', '总销量']
                growth_rate = (h2_sales - h1_sales) / h1_sales * 100
                
                report += f"""
- 上半年销量: {h1_sales:,.0f}
- 下半年销量: {h2_sales:,.0f}
- 下半年较上半年增长: {growth_rate:.2f}%
"""
            
            with open('2025年O2O生意分析报告.md', 'w', encoding='utf-8') as f:
                f.write(report)
            
            print("✅ 分析报告已保存为 '2025年O2O生意分析报告.md'")
            
    except Exception as e:
        print(f"❌ 分析过程中发生错误: {str(e)}")
    finally:
        if 'connection' in locals():
            connection.close()
            print("\n🔌 数据库连接已关闭")

if __name__ == "__main__":
    analyze_2025_business()