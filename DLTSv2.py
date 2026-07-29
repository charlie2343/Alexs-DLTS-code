import collect_data as cd
import signal_processing as sp
import matplotlib.pyplot as plt
import plot as plot

# Keep in mind that gain and digitization voltage affect apparent smoothness of waveform
# Digitization voltage  = Vpp / 2^8
# Max amplitude = |V_femto| = G * |V_sig|
# Vpp / 256 = 0.01 * G * |V_sig|
# Increasing gain makes signal more significant compared to noise (better strategy)
# Decreasing Vpp makes noise less significant compared to signal
# This could actually present a problem if the waveform amplitude changes over time
# But overall this wouldn't be much of an issue with higher resolution
# Also you want offset to be half of Vpp

# Oscilloscope parameters
sr = 100e6
num_waveforms = 1
WAV_CH = 1 + 1
SIG_CH = 0 + 1

# Collect data
avg_data1 = cd.collect(sr, num_waveforms)


import niscope
import hightime

with niscope.Session('Dev1') as session:
    session.channels[0].configure_vertical(range=4.0, coupling=niscope.VerticalCoupling.DC)
    session.channels[1].configure_vertical(range=4.0, coupling=niscope.VerticalCoupling.DC)
    session.configure_horizontal_timing(
        min_sample_rate=100e6, min_num_pts=1000,
        ref_position=0.0, num_records=1, enforce_realtime=True)
    session.configure_trigger_immediate()
    with session.initiate():
        wfm = session.channels[0].fetch(
            num_records=1, timeout=hightime.timedelta(seconds=5))
    print("got", len(wfm[0].samples), "samples:", wfm[0].samples[:5])


# Or open existing data
# avg_data = cd.open("/Users/admin/Documents/VSCode/DLTS/DLTS", "Data1", "mac")
# avg_data1 = cd.open("C:/Users/Andy/Documents/Alex-DLTS/DLTS_Code/DLTS", "Data4")
# avg_data2 = cd.open("C:/Users/Andy/Documents/Alex-DLTS/DLTS_Code/DLTS", "Data5")
# plt.plot(avg_data[0], avg_data[SIG_CH])
# plt.show()

# PROCESSING
# decon_sig2 = sp.deconvolve_W(avg_data2, SIG_CH, 1e-2)
# Plot deconvolved data
# plt.plot(decon_sig[0], decon_sig[1], label='Original Signal', color='red')
# plt.show()
# cut_data2, fit_y2, params2 = sp.exp_fit2(decon_sig2)

# PLOTTING
# plot.plotter2(avg_data2, decon_sig2, cut_data2, fit_y2, params2, WAV_CH, SIG_CH)



import numpy as np
import matplotlib.pyplot as plt
import signal_processing as sp

def plotter1(avg_data, SIG_CH):

    # Rescale time axis for ease of reading (does not modify avg_data[0] but generates a copy)
    t, unit = sp.rescale(avg_data[0])
    t_cut, unused = sp.rescale(cut_data[0])

    # Unpack fit parameters (including rescaling time constant)
    # A, f1, c = params
    # T1_arr = np.array([1/f1])
    # T1_arr = sp.rescale(T1_arr)
    # T1 = T1_arr[0]

    # Plot full averaged data
    # plt.plot(avg_data[0], avg_data[WAV_CH], label='Waveform', color='orange')
    plt.plot(t, avg_data[SIG_CH], label='Signal', color='blue')

   



    # Plot residual
    plt.xlabel(f'Time ({unit})')
    plt.ylabel('Voltage (V)')
    plt.legend()
    plt.show()


# plotter1(avg_data1,1)