import pandas as pd

# 设置pandas显示选项，显示所有列且不截断
pd.set_option('display.max_columns', None)  # 显示所有列
pd.set_option('display.width', None)       # 自动调整宽度以完整显示

train_df = pd.read_csv('data/test_data.csv', encoding='gbk')
# 显示读取的数据
if 'train_df' in locals():
    print(f"数据形状: {train_df.shape}")
    print(train_df)
    print("\n列名:")
    print(train_df.columns.tolist())