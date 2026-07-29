# -*- coding: utf-8 -*-
"""
Created on Mon Apr  3 13:20:43 2023

@author: Andy Chan & Tristan O'Neill
"""



import pyvisa
import time

rm = pyvisa.ResourceManager()
print(rm.list_resources())

srs = rm.open_resource('GPIB0::19::INSTR')

srs.timeout= 3000
srs.write("quit")
srs.clear()
time.sleep(0.2)
ah = rm.open_resource('GPIB0::28::INSTR')

srs.write('CONN 3,"quit"')
#opens connection to port 3. All commands now go directly to port 3. To close this connection, write "quit"
srs_idn = srs.query("*IDN?")
ah_idn = ah.query("SH")

print(srs_idn)
print(ah_idn)


srs.write("OPON") #output on
srs.write("*RST")
srs.write("VOLT 0.2")
print(srs.query("VOLT?"))


srs.write("OPOF") #output off
srs.write('quit') #end session with port 3
srs.close()


ah.write("RST")
ah.write("BRIGHT CAP 5")
ah.write("UNIT 2")