# Run from any directory using make -C /path/to/fpga check.
PYTHON ?= python3
DEVICE = --25k --package CABGA381 --speed 6
PNR = nextpnr-ecp5 $(DEVICE) --seed 1 --freq 50

.PHONY: check pins synth sim fit versions parlio sdram adc
check: versions pins sim synth fit parlio sdram adc

versions:
	@yosys -V
	@nextpnr-ecp5 --version
	@ecppack --version

build:
	mkdir -p build

pins: | build
	$(PYTHON) pins.py --lpf build/heartbeat.lpf
	$(PYTHON) sdram_pins.py

sim: | build
	iverilog -g2012 -s heartbeat_tb -o build/heartbeat.vvp rtl/heartbeat.v tb/heartbeat_tb.v
	vvp build/heartbeat.vvp
	iverilog -g2012 -s parlio_tb -o build/parlio.vvp rtl/parlio_echo.v tb/parlio_tb.v
	vvp build/parlio.vvp
	iverilog -g2012 -s sdram_tb -o build/sdram.vvp rtl/sdram_bist.v tb/sdram_tb.v
	vvp build/sdram.vvp
	vvp build/sdram.vvp +corrupt
	iverilog -g2012 -s adc_tb -o build/adc.vvp rtl/adc_demo.v tb/adc_tb.v
	vvp build/adc.vvp

synth: pins
	yosys -q -l build/heartbeat.yosys.log -p 'read_verilog rtl/heartbeat.v; synth_ecp5 -top heartbeat -json build/heartbeat.json'
	$(PNR) --json build/heartbeat.json --lpf build/heartbeat.lpf --textcfg build/heartbeat.config --report build/heartbeat.report.json --log build/heartbeat.pnr.log
	ecppack build/heartbeat.config build/heartbeat.bit
	$(PYTHON) check_fit.py verify heartbeat

# Exercise all board and edge GPIO sites at once. Do not create a bitstream for
# this synthetic test circuit. It deliberately ignores the real I/O directions.
fit: pins
	$(PYTHON) check_fit.py generate
	yosys -q -l build/fit.yosys.log -p 'read_verilog build/fit.v; synth_ecp5 -top fit -json build/fit.json'
	$(PNR) --json build/fit.json --lpf build/fit.lpf --textcfg build/fit.config --report build/fit.report.json --log build/fit.pnr.log
	$(PYTHON) check_fit.py verify fit

parlio: pins
	$(PYTHON) pins.py --demo parlio --lpf build/parlio.lpf
	yosys -q -l build/parlio.yosys.log -p 'read_verilog rtl/parlio_echo.v rtl/parlio_demo.v; synth_ecp5 -top parlio_demo -json build/parlio.json'
	$(PNR) --json build/parlio.json --lpf build/parlio.lpf --textcfg build/parlio.config --write build/parlio.packed.json --report build/parlio.report.json --log build/parlio.pnr.log
	ecppack build/parlio.config build/parlio.bit
	$(PYTHON) check_fit.py verify parlio

sdram: pins
	$(PYTHON) pins.py --demo sdram --lpf build/sdram.lpf
	yosys -q -l build/sdram.yosys.log -p 'read_verilog rtl/sdram_bist.v; synth_ecp5 -top sdram_bist -json build/sdram.json'
	$(PNR) --json build/sdram.json --lpf build/sdram.lpf --write build/sdram.packed.json --textcfg build/sdram.config --report build/sdram.report.json --log build/sdram.pnr.log
	ecppack build/sdram.config build/sdram.bit
	$(PYTHON) check_fit.py verify sdram

adc: pins
	$(PYTHON) pins.py --demo adc --lpf build/adc.lpf
	yosys -q -l build/adc.yosys.log -p 'read_verilog rtl/adc_demo.v; synth_ecp5 -top adc_demo -json build/adc.json'
	$(PNR) --json build/adc.json --lpf build/adc.lpf --textcfg build/adc.config --report build/adc.report.json --log build/adc.pnr.log
	ecppack build/adc.config build/adc.bit
	$(PYTHON) check_fit.py verify adc
