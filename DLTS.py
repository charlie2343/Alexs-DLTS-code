import NI_USB5133_Communication_v2 as scope5133
import niscope
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
import numpy as np

sr = 100e6
num_waveforms = 50
TIA_CH = 2
SIG_CH = 1

# current session
NI5133 = niscope.Session('Dev1')  
#  t = 20e-6
# configure current session
num_samples = scope5133.config5133_single(NI5133, vpp0=4, vpp1=4, t=10e-6, sr=sr, offset0=0, offset1=0, trigger_out=True)
#NI5133.configure_trigger_edge(trigger_source="0", level=0.1, slope=niscope.TriggerSlope.NEGATIVE, trigger_coupling=niscope.TriggerCoupling.DC)
NI5133.configure_trigger_immediate()

# execute acquisition
# data[0] --> t
# data[1] --> CH0
# data[2] --> CH1
# waveforms[i] = data
waveforms = []
for i in range(num_waveforms):
    waveforms.append(scope5133.exe5133_single(NI5133, num_samples, plot=False, path = "C:\\Users\\Andy\\Documents\\Scope_data_charlie"))

# end session
NI5133.close()

# PROCESSING ------------------------------------------------------------------------------------------

# Calculate averages
# y_avg = data.mean()
# x_avg = (1/sr) * num_samples * 0.5

# Average all of the waveforms, create a master array to do so
#print(f"waveforms: {waveforms}")
stacked = np.stack(waveforms)
avg_data = np.mean(stacked, axis=0)

#print(f"shape of waveforms {waveforms.shape}")
#print(f"shape of stacked = {stacked.shape}")
print(f"avg data: {avg_data} shape {avg_data.shape}")

##------------------------------------------------------------------------------------------



# # Maybe save this for LATER:
# # Data rescaling (DO THIS BEFORE cutting data)
# if avg_data[0][-1] < 100e-6:
#     avg_data[0] *= 1e6
#     unit = 'us'
# elif avg_data[0][-1] < 100e-3:
#     avg_data[0] *= 1e3
#     unit = 'ms'
# else:
#     unit = 's'

# # plt.plot()
# # plt.xlabel(f'Time ({unit})')
# # plt.ylabel('Voltage (V)')
# # plt.legend()
# # plt.show()


# # Use rise times of Femto to determine which portion of the data to cut off, just gonna say 1us now to be safe for 10e3, 10e4
# # Although this is already automatically done by the np.argmin! 
# x_min = np.argmin(avg_data[SIG_CH]) + 100

# # Plot vertical line at peak
# # plt.axvline(x=data[0, x_min], color='red')

# # Cut the transient data so it starts at the peak
# # Also zero the transient on x and y
# # CH0 is useless at this point, may just end up cutting it out altogether
# cut_data = avg_data[:, x_min:].copy()
# #cut_data[0] -= avg_data[0, x_min]
# #cut_data[SIG_CH] -= cut_data[SIG_CH].max() # if you use data instead of cut_data then fwd current will be included

# # Models the expected transient format so it can be passed into curve_fit
# # Vertical offset c not necessary due to adjustment of cut_data
# # fe = 1/Te --> rate of emission
# # def exp_func(t, a, f1, b, f2):
# def exp_func(t, a, f1):
#     return -a*np.exp(-f1*t) #-b*np.exp(-f2*t)

# low_bounds = [0,0] #0,0]
# high_bounds = [np.inf, np.inf] #, np.inf, np.inf]
# params, cv = curve_fit(exp_func, cut_data[0], cut_data[SIG_CH], bounds=(low_bounds, high_bounds))
# # a, f1, b, f2 = params
# a, f1 = params

# fit_y = -a*np.exp(-f1*cut_data[0]) #-b*np.exp(-f2*cut_data[0])

# # PLOTTING ------------------------------------------------------------------------------------------
# Plot original data
GAIN = 1e4
RESISTANCE = 9.98 * 1e3
avg_data[TIA_CH] += 0.0023
avg_data[SIG_CH] -= 0.03935
# plt.plot(avg_data[0], avg_data[TIA_CH], label='TIA')
# plt.plot(avg_data[0], avg_data[SIG_CH], label='Signal')
resistances = avg_data[SIG_CH] /(avg_data[TIA_CH]/GAIN)
resistance = np.mean(resistances)
print(f"derived resistance is {resistance} \n Percent Err: {np.abs((RESISTANCE-resistance)*100)/RESISTANCE}")

# # Plot cut data
# plt.plot(avg_data[0], avg_data[SIG_CH], label='Transient')
# plt.xlabel(f'Time ()')
# plt.ylabel('Voltage (V)')
# plt.legend()
# plt.show()

def load_saved(path, prefix):
    wf_buffer, wf_info = scope5133.waveform_open(path, prefix)
    return scope5133.waveform_construct(wf_buffer, wf_info)   # -> [t, ch0, ch1]

path = "C:\\Users\\Andy\\Documents\\Scope_data_charlie"

# previously saved acquisition
old_data = load_saved(path, "20260727_131013_NI5133_Acquisition")

# new one is avg_data from this run
# plt.plot(old_data[0],  old_data[TIA_CH], label='TIA (old)',    linestyle='--')
# plt.plot(old_data[0],  old_data[SIG_CH], label='Signal (old)', linestyle='--')
plt.plot(avg_data[0],  avg_data[TIA_CH], label='TIA (new)')
plt.plot(avg_data[0],  avg_data[SIG_CH], label='Signal (new)')

plt.xlabel('Time (s)')
plt.ylabel('Voltage (V)')
plt.legend()
plt.show()