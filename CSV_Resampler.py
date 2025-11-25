import pandas as pd
import numpy as np
from scipy.interpolate import interp1d

def round_to_significant_figs(value, sig_figs=6):
    """
    将数值四舍五入到指定有效数字位数
    例如: 0.000005123 -> 0.000005000 (6位有效数字: 5.00000e-6)
         1.23456789 -> 1.23457
         12.3456789 -> 12.3457
    """
    if value == 0:
        return 0.0
    
    # 计算需要保留的小数位数
    # 对于5e-6 (0.000005), log10= -5.3, floor= -6, sig_figs-(-6)-1=11位小数
    decimal_places = sig_figs - int(np.floor(np.log10(abs(value)))) - 1
    
    return round(value, decimal_places)

def resample_voltage_csv(file_path, new_sampling_rate, time_column='time', output_file=None, time_sig_figs=6):
    """
    读取CSV文件并对电压波形进行重采样，时间点严格对齐到采样周期
    
    参数:
        file_path: CSV文件路径
        new_sampling_rate: 新的采样率(Hz)，如200000表示200kHz
        time_column: 时间列的列名，默认为'time'
        output_file: 输出文件路径，如果不指定则返回DataFrame
        time_sig_figs: 时间数据的有效数字位数，默认为6
    """
    # 读取CSV文件
    df = pd.read_csv(file_path)
    
    # 检查时间列是否存在
    if time_column not in df.columns:
        raise ValueError(f"时间列 '{time_column}' 不存在于CSV文件中")
    
    # 获取电压列（除时间列外的所有列）
    voltage_columns = [col for col in df.columns if col != time_column]
    
    if not voltage_columns:
        raise ValueError("未找到电压数据列")
    
    print(f"检测到 {len(voltage_columns)} 列电压数据: {voltage_columns}")
    
    # 转换时间列为数值类型
    try:
        time_data = pd.to_numeric(df[time_column])
    except:
        time_data = pd.to_datetime(df[time_column])
        time_data = (time_data - time_data.iloc[0]).total_seconds()
    
    # 确保时间数据已排序
    if not time_data.is_monotonic_increasing:
        print("警告：时间数据未排序，正在进行排序...")
        df_sorted = df.sort_values(time_column)
        time_data = pd.to_numeric(df_sorted[time_column])
        voltage_data_dict = {col: df_sorted[col].values for col in voltage_columns}
    else:
        voltage_data_dict = {col: df[col].values for col in voltage_columns}
    
    # 计算采样周期（对于200kHz，周期为5e-6秒）
    period = 1.0 / new_sampling_rate
    
    # 生成对齐到周期整数倍的时间序列
    start_time = float(time_data.min())
    end_time = float(time_data.max())
    
    # 计算采样点数量
    num_samples = int(np.floor((end_time - start_time) / period)) + 1
    
    # 生成严格对齐的时间序列
    new_time = start_time + np.arange(num_samples) * period
    
    # 将时间四舍五入到六位有效数字
    # 这确保时间值具有一致的精度，同时保持周期对齐
    new_time_rounded = np.array([round_to_significant_figs(t, time_sig_figs) for t in new_time])
    
    print(f"原始数据时间范围: [{start_time:.6f}, {end_time:.6f}] 秒")
    print(f"采样周期: {period:.6e} 秒 ({period*1e6:.3f} μs)")
    print(f"重采样点数: {len(new_time)}")
    print(f"第一个时间点: {new_time_rounded[0]:.6e} 秒")
    print(f"第二个时间点: {new_time_rounded[1]:.6e} 秒 (间隔: {new_time_rounded[1]-new_time_rounded[0]:.6e} 秒)")
    print(f"最后两个点间隔: {new_time_rounded[-1]-new_time_rounded[-2]:.6e} 秒")
    
    # 验证是否为周期整数倍（考虑浮点数精度容差）
    time_diffs = np.diff(new_time_rounded)
    if np.allclose(time_diffs, period, rtol=1e-10, atol=1e-15):
        print("✓ 时间间隔验证通过：所有间隔都等于采样周期")
    else:
        print("⚠ 警告：时间间隔存在微小偏差（可能是有效数字舍入导致）")
        print(f"  最小间隔: {time_diffs.min():.6e} 秒")
        print(f"  最大间隔: {time_diffs.max():.6e} 秒")
    
    # 创建结果DataFrame
    result_df = pd.DataFrame({time_column: new_time_rounded})
    
    # 对每一列电压进行重采样
    for col in voltage_columns:
        voltage_data = voltage_data_dict[col]
        
        # 创建插值函数
        interp_func = interp1d(
            time_data, 
            voltage_data, 
            kind='linear', 
            bounds_error=False, 
            fill_value='extrapolate'
        )
        
        # 计算新时间点对应的电压值
        new_voltage = interp_func(new_time)  # 使用原始未取整的时间进行插值
        
        # 添加到结果DataFrame
        result_df[col] = new_voltage
        
        print(f"完成列 '{col}' 的重采样")
    
    # 如果指定输出文件，则保存
    if output_file:
        # 设置CSV显示格式（时间列使用科学计数法保证精度）
        # 或者使用普通浮点数格式，保留足够小数位
        result_df.to_csv(output_file, index=False, float_format='%.9g')
        print(f"结果已保存到: {output_file}")
    
    return result_df

# 使用示例
if __name__ == "__main__":
    # 示例：200kHz重采样（5μs间隔），时间保留6位有效数字
    input_file = "Full_Bridge_PriRes_STARTUP.csv"
    output_file = "resampled_2MHz.csv"
    sampling_rate = 2000000  # 200kHz
    
    try:
        result = resample_voltage_csv(
            file_path=input_file,
            new_sampling_rate=sampling_rate,
            time_column='time',
            output_file=output_file,
            time_sig_figs=6
        )
        
        print("\n重采样结果预览:")
        print(result.head(10))
        
        print(f"\n时间间隔验证（前5个）:")
        for i in range(1, min(6, len(result))):
            interval = result['time'].iloc[i] - result['time'].iloc[i-1]
            print(f" 点{i-1}到点{i}: {interval:.6e} 秒 ({interval*1e6:.3f} μs)")
            
    except Exception as e:
        print(f"处理过程中出现错误: {e}")