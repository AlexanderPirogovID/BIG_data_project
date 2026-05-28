import pandas as pd
import os
import glob
import re
import matplotlib.pyplot as plt
import seaborn as sns

def load_academic_records():
    all_files = glob.glob('*20*.xls*')
    
    oo1_docs = [f for f in all_files if 'СВОД' not in f and 'СПО' not in f and '~$' not in f]
    spo_docs = [f for f in all_files if 'СПО' in f and '~$' not in f]
    
    oo1_metrics = {}
    for f in oo1_docs:
        year = int(re.search(r'20\d\d', f).group(0))
        excel_obj = pd.ExcelFile(f)
        target_sheet = [s for s in excel_obj.sheet_names if '2.1.1' in s][0]
        matrix = pd.read_excel(f, sheet_name=target_sheet, header=None)
        
        idx_9 = idx_10 = -1
        for r in range(min(30, matrix.shape[0])):
            for c in range(matrix.shape[1]):
                cell_val = str(matrix.iloc[r, c]).strip()
                if cell_val == '9-й класс': idx_9 = c
                elif cell_val == '10-й класс': idx_10 = c
                
        row_target = -1
        for r in range(min(50, matrix.shape[0])):
            cell_val = str(matrix.iloc[r, 0]).strip()
            if 'В них обучающихся (сумма строк' in cell_val or 'Всего обучающихся' in cell_val:
                row_target = r
                break
        if row_target == -1:
            for r in range(min(50, matrix.shape[0])):
                if 'Итого классов' in str(matrix.iloc[r, 0]):
                    row_target = r + 1
                    break
                    
        oo1_metrics[year] = {'9_grade': int(matrix.iloc[row_target, idx_9]), '10_grade': int(matrix.iloc[row_target, idx_10])}
        
    spo_metrics = {}
    for f in spo_docs:
        year = int(re.search(r'20\d\d', f).group(0))
        excel_obj = pd.ExcelFile(f)
        target_sheet = [s for s in excel_obj.sheet_names if '2.1.1' in s or '2_1_1' in s][0]
        matrix = pd.read_excel(f, sheet_name=target_sheet, header=None)
        
        total_spo = 0
        for r in range(min(50, matrix.shape[0])):
            cell_val = str(matrix.iloc[r, 0]).strip().lower()
            if 'основного общего образования – всего' in cell_val or 'основного общего образования - всего' in cell_val:
                try:
                    total_spo += int(matrix.iloc[r, 5])
                except:
                    pass
        spo_metrics[year] = total_spo
        
    return oo1_metrics, spo_metrics

if __name__ == '__main__':
    oo1_data, spo_data = load_academic_records()

    timeline = sorted(oo1_data.keys())
    compiled_stats = []
    
    for i in range(len(timeline)):
        year_now = timeline[i]
        grade10_now = oo1_data[year_now]['10_grade']
        spo_now = spo_data.get(year_now, 0)
        
        if i > 0:
            year_prev = timeline[i-1]
            grade9_prev = oo1_data[year_prev]['9_grade']
            to_10_ratio = grade10_now / grade9_prev * 100
            to_spo_ratio = spo_now / grade9_prev * 100
        else:
            grade9_prev = None
            to_10_ratio = None
            to_spo_ratio = None
            
        compiled_stats.append({
            'Year': year_now,
            '9th_grade_prev': grade9_prev,
            '10th_grade_curr': grade10_now,
            'pct_to_10': to_10_ratio,
            'spo_admitted_curr': spo_now,
            'pct_to_spo': to_spo_ratio
        })

    summary_df = pd.DataFrame(compiled_stats)
    summary_df = summary_df[summary_df['Year'] >= 2019]

    print("=" * 70)
    print(" СВОДНАЯ СТАТИСТИЧЕСКАЯ ТАБЛИЦА ПЕРЕХОДОВ УЧАЩИХСЯ")
    print("=" * 70)
    print(summary_df.to_string(index=False))
    print("=" * 70)

    report_lines = []
    report_lines.append("АНАЛИТИЧЕСКИЙ СРЕЗ: ОБРАЗОВАТЕЛЬНЫЕ ТРАЕКТОРИИ ВЫПУСКНИКОВ 9-Х КЛАССОВ")
    report_lines.append("")
    
    for i, row in summary_df.iterrows():
        yr = int(row['Year'])
        g10 = int(row['10th_grade_curr'])
        spo = int(row['spo_admitted_curr'])
        
        if pd.isna(row['pct_to_10']):
            report_lines.append(f"Мониторинг распределения в {yr} году:")
            report_lines.append(f"  • Окончили 9 класс в {yr-1} г.: сведения отсутствуют (нет исходного файла)")
            report_lines.append(f"  • Зачислены в 10 класс: {g10:,} чел.".replace(',', ' '))
            report_lines.append(f"  • Направились в учреждения СПО: {spo:,} чел.".replace(',', ' '))
            report_lines.append("")
        else:
            g9 = int(row['9th_grade_prev'])
            p10 = row['pct_to_10']
            pspo = row['pct_to_spo']
            report_lines.append(f"Мониторинг распределения в {yr} году:")
            report_lines.append(f"  • Окончили 9 класс в {yr-1} г.: {g9:,} чел.".replace(',', ' '))
            report_lines.append(f"  • Зачислены в 10 класс: {g10:,} чел. ({p10:.1f}%)".replace(',', ' '))
            report_lines.append(f"  • Направились в учреждения СПО: {spo:,} чел. ({pspo:.1f}%)".replace(',', ' '))
            report_lines.append("")

    report_lines.append("Ключевые тенденции:")
    report_lines.append("Данные демонстрируют планомерное сокращение процента выпускников 9-х классов, выбирающих среднее общее образование ")
    
    first_valid = summary_df.dropna(subset=['pct_to_10']).iloc[0]
    last_valid = summary_df.iloc[-1]
    
    report_lines.append(f"(с {first_valid['pct_to_10']:.1f}% в {int(first_valid['Year'])} году до {last_valid['pct_to_10']:.1f}% в {int(last_valid['Year'])} году).")
    report_lines.append("Параллельно фиксируется рост популярности программ СПО среди девятиклассников ")
    report_lines.append(f"(показатель увеличился с {first_valid['pct_to_spo']:.1f}% до {last_valid['pct_to_spo']:.1f}%).")
    
    final_report = "\n".join(report_lines)
    print(final_report)
    print("=" * 70)
    

    sns.set_theme(style="ticks")
    plt.figure(figsize=(10, 5.5))

    plt.plot(summary_df['Year'], summary_df['pct_to_10'], marker='D', color='darkblue', label='Переход в 10 класс (%)', linewidth=2)
    plt.plot(summary_df['Year'], summary_df['pct_to_spo'], marker='X', color='crimson', label='Поступление в СПО (%)', linewidth=2)

    plt.title('Динамика распределения выпускников 9 классов после окончания ступени', fontsize=12, fontweight='bold')
    plt.xlabel('Год мониторинга', fontsize=10)
    plt.ylabel('Процент от общего числа выпускников прошлых лет', fontsize=10)
    plt.legend(loc='best')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.ylim(0, 100)

    for i, row in summary_df.iterrows():
        if not pd.isna(row['pct_to_10']):
            plt.text(row['Year'], row['pct_to_10'] + 3, f"{row['pct_to_10']:.1f}%", ha='center', fontsize=9)
        if not pd.isna(row['pct_to_spo']):
            plt.text(row['Year'], row['pct_to_spo'] + 3, f"{row['pct_to_spo']:.1f}%", ha='center', fontsize=9)

    plt.tight_layout()
    plt.savefig('educational_trends.png', dpi=300)
    print("Визуализация трендов сохранена в файл educational_trends.png")
    print("=" * 70)