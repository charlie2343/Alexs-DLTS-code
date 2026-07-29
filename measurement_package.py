import pyvisa
import os
import time
import pprint
import csv


def frange(start, stop, step):
    n = int(round((stop - start) / step)) + 1
    for i in range(n):
        yield round(start + i * step, 4)

def generate_single_pund_cycle(step_size, range_max):
    # 生成一个基本的 pund cycle

    P_1up = [round(x, 4) for x in frange(0, range_max, step_size)]
    # P 段：2.0V → 0V
    P_1down = [round(x, 4) for x in frange(range_max - step_size, 0.0, -step_size)]
    # U (Up) 段：0.5V → 2.0V
    U_1up = [round(x, 4) for x in frange(step_size, range_max, step_size)]
    # U 段：2.0V → 0V
    U_1down = [round(x, 4) for x in frange(range_max - step_size, 0.0, -step_size)]
    # N (Negative) 段：0V → -2.0V
    N_1down = [round(x, 4) for x in frange(-step_size, -range_max, -step_size)]
    # N 段：-2.0V → 0V
    N_1up = [round(x, 4) for x in frange(-range_max + step_size, 0.0, step_size)]
    # D (Down) 段：0V → -2.0V
    D_1down = [round(x, 4) for x in frange(-step_size, -range_max, -step_size)]
    # D 段：-2.0V → -0.05V
    D_1up = [round(x, 4) for x in frange(-range_max + step_size, -step_size, step_size)]
    
    return P_1up + P_1down + U_1up + U_1down + N_1down + N_1up + D_1down + D_1up

def generate_single_sweep(step_size, range_max):
    up = [round(x, 4) for x in frange(0, range_max, step_size)]
    down = [round(x, 4) for x in frange(range_max - step_size, -range_max, -step_size)]
    back = [round(x, 4) for x in frange(-range_max + step_size, -step_size, step_size)]
    return up + down + back

def generate_triangle_sweep(step_size, range_max, orientation):
    if orientation == "up":
        up = [round(x, 4) for x in frange(-range_max, range_max, step_size)]
        down = [round(x, 4) for x in frange(range_max - step_size, -range_max, -step_size)]
    elif orientation == "down":
        up = [round(x, 4) for x in frange(range_max, -range_max, -step_size)]
        down = [round(x, 4) for x in frange(-range_max + step_size, range_max, step_size)]
    return up + down 

def generate_voltage_points(type, num_cycles, step_size, range_max):
    all_voltages = []
    if type == "pund":
        for i in range(num_cycles):
            all_voltages.extend(generate_single_pund_cycle(step_size, range_max))

    elif type == "sweep":
        for i in range(num_cycles):
            all_voltages.extend(generate_single_sweep(step_size, range_max))
    elif type == "triangle_d":
        for i in range(num_cycles):
            all_voltages.extend(generate_triangle_sweep(step_size, range_max, orientation="down"))
    elif type == "triangle_u":
        for i in range(num_cycles):
            all_voltages.extend(generate_triangle_sweep(step_size, range_max, orientation="up"))
        
        
    print(all_voltages)
    print(f"总共生成 {len(all_voltages)} 个电压点，包含 {num_cycles} 个 {type} cycle")

    return all_voltages