# import sys
# from pathlib import Path

# # Calculate the path to the parent directory (one folder up)
# parent_dir = str(Path(__file__).resolve().parent.parent)

# # Add the parent directory to the system path if it isn't already there
# if parent_dir not in sys.path:
#     sys.path.insert(0, parent_dir)

import pyvisa
import os
import time
import csv
from measurement_package import generate_voltage_points
import NI_USB5133_Communication_v2 as scope5133
import niscope
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
import numpy as np
#import data_management
import data_management_claude as data_management

sr = 100e6
num_waveforms = 50
TIA_CH = 2
SIG_CH = 1
GAIN = 1e4
RESISTANCE = 9.98 * 1e3
CH0_CORRECTION = 0.0023
CH1_CORRECTION = 0.063
warm_start_time = {
    0:  0.04,
    1:  0.08,
    2:  0.14,
    3:  0.25,
    4:  0.5,
    5:  1,
    6:  2,
    7:  4,
    8:  8,
    9:  15,
    10: 30,
    11: 60,
    12: 120,
    13: 250,
    14: 500,
    15: 1000,
}


# current session
NI5133 = niscope.Session('Dev2')  
#  t = 20e-6
# configure current session
num_samples = scope5133.config5133_single(NI5133, vpp0=4, vpp1=4, t=10e-6, sr=sr, offset0=0, offset1=0, trigger_out=True)
#NI5133.configure_trigger_edge(trigger_source="0", level=0.1, slope=niscope.TriggerSlope.NEGATIVE, trigger_coupling=niscope.TriggerCoupling.DC)
NI5133.configure_trigger_immediate()


rm = pyvisa.ResourceManager()
srs = rm.open_resource('GPIB0::19::INSTR') 
ah = rm.open_resource('GPIB0::28::INSTR')
SRS_PORT = 3


def setup_ah(avg_time, dc_bias,  V_max, bias):
    ah.write(f"AV {avg_time}")  # 
    time.sleep(0.5)
    if bias: 
        ah.write(f"BI {dc_bias}")   # 启用DC bias mode 2对应的电阻
        time.sleep(0.5)
    ah.write(f"V {V_max}")      # 设置测量电压
    time.sleep(1)
    ah.write("UNITS 4")
    time.sleep(0.5)
    return warm_start_time[avg_time]
    


def set_srs_voltage(voltage):
    srs.write("OPON")
    srs.write(f"VOLT {voltage}")
    actual_voltage = srs.query("VOLT?")
    return actual_voltage

def measure_ah(sleep_time):
    # time.sleep(2)
    result = ah.query("SI")
    # time.sleep(sleep_time)
    # result = ah.read()
    # 例：C= 5.93096     PF L= 1.587       NS V= 0.100   V
    try:
        c_str = result.split('C=')[1].split('PF')[0].strip()
        l_str = result.split('L=')[1].split('GO')[0].strip()

        capacitance = float(c_str)
        loss = float(l_str)
    except Exception:
        capacitance, loss = None, None
        
    # 返回为一个列表
    return capacitance, loss, result


def open_srs_conn():
    # Clear SRS in case there was a failed run previously and the port connection needs to be closed.
    srs.timeout= 3000
    srs.write("quit")
    srs.clear()
    time.sleep(0.2)

    srs.write(f'CONN {SRS_PORT},"quit"')

def close_srs_conn():
    srs.write("*RST")
    srs.write('quit')
    srs.close()

def butterfly_loop_measure(voltages):
    data = []
    open_srs_conn()
    for v in voltages + [0]:
        actual_v = set_srs_voltage(v)
        capacitance, loss, raw = measure_ah(sleep_time=2)
        print(f"Bias: {actual_v} V, Capacitance: {capacitance} pF, Loss: {loss} GO")
        data.append([actual_v, capacitance, loss, raw])
    close_srs_conn()
    return data


def collect_scope_power(scope, averages, voltage):
    # average `averages` single acquisitions, apply the same channel corrections as the R calc
    waveforms = [scope5133.exe5133_single(scope, num_samples, plot=False, save=False)
                 for _ in range(averages)]
    avg_data = np.mean(np.stack(waveforms), axis=0)

    tia = avg_data[TIA_CH] + CH1_CORRECTION + voltage
    sig = avg_data[SIG_CH]
    time = avg_data[0]

    current = tia / GAIN            # A, TIA transimpedance gain
    power = sig * current
    raw_data = [time, sig, current]
    avg_power = np.mean(voltage * current *2)  # W, average instantaneous power over the record
    return avg_power, raw_data


def hot_cap(voltages, scope, averages):
    data = []
    open_srs_conn()
    for v in voltages + [0]:
        actual_v = set_srs_voltage(v)
        capacitance, loss, raw = measure_ah(sleep_time=2)
        print(f"{raw} of type {type(raw)}")
        power, scope_raw = collect_scope_power(scope, averages)
        print(f"Bias: {actual_v} V, Capacitance: {capacitance} pF, "
              f"Loss: {loss} GO, Power: {power:.4g} W")
        data.append([actual_v, capacitance, loss, power, raw, scope_raw])
    close_srs_conn()
    return data


def reset_instruments():
    ah.write("RST")

def save_to_csv(filename, data):
    # 自动创建文件夹
    folder = os.path.dirname(filename)
    if folder and not os.path.exists(folder):
        os.makedirs(folder)
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['External Bias (V)', 'Capacitance (pF)', 'Loss', 'Power (W)', 'Raw Data', 'Scope Raw'])
        writer.writerows(data)



def hot_cap_db(voltages, scope, averages, setup_id, get_raw_scope_):
    conn = data_management.get_connection()
    open_srs_conn()
    for v in voltages + [0]:
        start_time = time.time()
        print(f"requested_voltage {v}")
        actual_v = set_srs_voltage(v)
        power, scope_raw = collect_scope_power(scope, averages, voltage = v)
        print(f"Power is {power}, time elapsed scope measurement {time.time() - start_time}")
        capacitance, loss, raw = measure_ah(sleep_time=2)
        #print(f"{raw} of type {type(raw)}")

        print(f"SRS Voltage: {actual_v} V, Capacitance: {capacitance} pF, "
              f"Loss: {loss} GO, Power: {power*1e6:.4g} uW, cap measure time {time.time() - start_time}")
        data_management.save_measurement(conn, setup_id,data_management.new_run_timestamp(),  actual_v, capacitance, loss, power, raw, scope_raw[0], scope_raw[1], scope_raw[2], get_raw_scope=get_raw_scope_)
        # capacitance, loss, raw = measure_ah(sleep_time=2)
        # data_management.save_measurement(conn, setup_id,data_management.new_run_timestamp(),  actual_v, capacitance, loss, power, raw, scope_raw[0], scope_raw[1], scope_raw[2], get_raw_scope=False)
    close_srs_conn()


def hot_cap_db_measure(num_measurements, scope, averages, setup_id):
    conn = data_management.get_connection()
    open_srs_conn()
    for measurement in range(0,num_measurements):
        start_time = time.time()
        capacitance, loss, raw = measure_ah(sleep_time=2)
        #print(f"{raw} of type {type(raw)}")
        power = 0
        scope_raw = [[],[],[]]
        data_management.save_measurement(conn, setup_id,data_management.new_run_timestamp(),  0, capacitance, loss, power, raw, scope_raw[0], scope_raw[1], scope_raw[2], get_raw_scope=False)
        print(f"Measurement number {measurement} out of {num_measurements} V, Capacitance: {capacitance} pF, "
                      f"Loss: {loss} GO, Power: {power*1e6:.4g} uW, Total measurement time {time.time() - start_time}")
    close_srs_conn()

def compute_voltages(resistance, max_wattage, watt_increments): 
    wattages = np.arange(0, max_wattage+watt_increments, watt_increments)
    ## divided by two because batt does +/-
    voltage =np.sqrt(wattages * resistance * 1e-6) /2
    return np.round(voltage, 3)
    
    

def main():
    #voltages = generate_voltage_points(type = 'triangle_d', num_cycles=1, step_size=0.3, range_max=3)  # 可以调整循环次数
    # voltages = np.linspace(0,1.825184922,5)
    # voltage = np.linspace(0,0.9989994995, 5)
    # voltages = compute_voltages(9.98*1e3, 100, 25)
    voltages = compute_voltages(33313, 250, 10)
    #print(f"asd;lfjasdf voltages {voltages}")
    voltages = np.concatenate((voltages, voltages[::-1]))
    #  voltages = voltages[::-1] 
    #voltages *= -1
    print(voltages)
    sleep_time = setup_ah(avg_time=5, dc_bias=2, V_max=0.02, bias = False)
    #print(measure_ah(1))
    # data = hot_cap(voltages,NI5133,100)
    # reset_instruments()
    # ## ouptuts bias voltage, capacitance, loss, power (watts), ah raw data, and scope_raw_data = [time, sig, tia]
    # save_to_csv(f'hot_capacitance_t{1}.csv', data)
    # print("w's in the chat")
    hot_cap_db(voltages, NI5133, 100, "sample_test_v8", True)
    #hot_cap_db_measure(7200, NI5133, 100, "4hr_bridge_test_v2")
    # reset_instruments()
 


if __name__ == "__main__":
    main()