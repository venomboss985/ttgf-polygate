# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

CHNL_OFFSET = [0, 2, 4, 6]

# Pulse control pin to set channel function
async def setChannelFunctionFromReset(dut, channel, func, verbose=False):
    dut._log.info(f"Setting CH{channel} to {func}")
    
    pulses = 0
    match (func):
        case "AND": pulses = 0
        case "OR" : pulses = 1
        case "XOR": pulses = 2
        case "REG": pulses = 3
        case _: dut._log.info(f"INVALID FUNCTION={func}"); pulses = -1

    assert pulses >= 0 and pulses <= 3
    
    for pulse in range(pulses):
        if verbose: dut._log.info(f"pulse={pulse+1}, {channel=}")
        dut.uio_in.value = int(dut.uio_in.value) ^ (1 << CHNL_OFFSET[channel])
        await ClockCycles(dut.clk, 1)
        dut.uio_in.value = int(dut.uio_in.value) ^ (1 << CHNL_OFFSET[channel])
        await ClockCycles(dut.clk, 1)

async def reset(dut):
    # Reset
    dut._log.info("~Reset~")
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)


# @cocotb.test()
async def testChannel(dut):
    # for channel in channels:
    dut._log.info("Testing all channels")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    reset(dut)

# @cocotb.test()
async def testReset(dut):
    dut._log.info(f"Testing rst_n")
    dut._log.info(f"{dut.rst_n.value=}")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    await reset(dut)

    dut._log.info(f"Initiating 1 clock cycle")
    await ClockCycles(dut.clk, 1)
    
    dut._log.info(f"Initiating 1 reset cycle")
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 1)
    assert dut.rst_n.value == 0
    
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)
    assert dut.rst_n.value == 1
    
    dut._log.info(f"Finished reset")

@cocotb.test()
async def testREG0(dut):
    channel = 0
    dut._log.info(f"Testing CH{channel} REG")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    await reset(dut)
    # Set output enable to always on
    dut.uio_in.value = 0b11110000

    await ClockCycles(dut.clk, 1)
    
    await setChannelFunctionFromReset(dut, channel, 'REG')

    # Input incrementer
    BITS = 8
    result = [0b10 for _ in range(BITS)]
    dut._log.info(f"shreg = {[f"{x:02b}" for x in result]}")
    dut._log.info(f"{CHNL_OFFSET[channel]=}")
    
    # Shift the full output
    for bit in range(BITS):
        dut.ui_in.value = 0b10 << CHNL_OFFSET[channel]
        await ClockCycles(dut.clk, 1)
        dut.ui_in.value = 0b00 << CHNL_OFFSET[channel]
        await ClockCycles(dut.clk, 1)
        # dut._log.info(f"{dut.uo_out.value=}")
        assert int(dut.uo_out.value) & (0b11 << CHNL_OFFSET[channel]) == (result[bit])
        
@cocotb.test()
async def testREG8(dut):
    channel = 0
    dut._log.info(f"Testing CH{channel} REG")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    await reset(dut)
    # Set output enable to always on
    dut.uio_in.value = 0b11110000

    await ClockCycles(dut.clk, 1)
    
    await setChannelFunctionFromReset(dut, channel, 'REG')

    # Input incrementer
    BITS = 8
    result = 0xEA
    dut._log.info(f"shreg = {bin(result)}")
    dut._log.info(f"{CHNL_OFFSET[channel]=}")
    
    # Shift the test value
    for bit in range(BITS):
        mask = ((0b1 << bit) & result) >> bit
        dut.ui_in.value = (0b10 + mask) << CHNL_OFFSET[channel] 
        await ClockCycles(dut.clk, 1)
        dut.ui_in.value = (0b00 + mask) << CHNL_OFFSET[channel]
        await ClockCycles(dut.clk, 1)
        # dut._log.info(f"{dut.uo_out.value=}")
        # assert int(dut.uo_out.value) & (0b11 << CHNL_OFFSET[channel]) == (0b10)
    
    # Test the output
    for bit in range(BITS):
            mask  = ((0b1 << bit) & result) >> bit
            nmask = ~mask & 0b1
            dut._log.info(f"{bin(mask)=}, {bin(nmask)=}")
            
            dut.ui_in.value = 0b10 << CHNL_OFFSET[channel] 
            await ClockCycles(dut.clk, 1)
            dut.ui_in.value = 0b00 << CHNL_OFFSET[channel]
            await ClockCycles(dut.clk, 1)
            res_mask = (nmask << 1) | mask
            dut._log.info(f"{bin(res_mask)=}")
            # dut._log.info(f"{dut.uo_out.value=}")
            assert int(dut.uo_out.value) & (0b11 << CHNL_OFFSET[channel]) == res_mask

# @cocotb.test()
async def testAND(dut):
    channel = 0
    dut._log.info(f"Testing CH{channel} AND")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    await reset(dut)
    # Set output enable to always on
    dut.uio_in.value = 0b11110000

    await ClockCycles(dut.clk, 1)
    
    await setChannelFunctionFromReset(dut, channel, 'AND')

    # Input incrementer
    for check in range(4):
        value = f"{check:02b}"
        A = int(value[-1])
        B = int(value[ 0])
        res = (A & B)
        n_res = ~(res) & 0b1
        
        result = (res << CHNL_OFFSET[channel]) | (n_res << CHNL_OFFSET[channel]+1)
        
        dut._log.info(f"{A=} & {B=} = {result:02b}")
        dut._log.info(f"{CHNL_OFFSET[channel]=}")
        
        dut.ui_in.value = check << CHNL_OFFSET[channel]
        await ClockCycles(dut.clk, 1)
        dut._log.info(f"{dut.uo_out.value=}")
        assert int(dut.uo_out.value) & (0b11 << CHNL_OFFSET[channel]) == (result << CHNL_OFFSET[channel])

# @cocotb.test()
async def testOR(dut):
    channel = 0
    dut._log.info(f"Testing CH{channel} OR")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    await reset(dut)
    # Set output enable to always on
    dut.uio_in.value = 0b11110000

    await ClockCycles(dut.clk, 1)
    
    await setChannelFunctionFromReset(dut, channel, 'OR')

    # Input incrementer
    for check in range(4):
        value = f"{check:02b}"
        A = int(value[-1])
        B = int(value[ 0])
        res = A | B
        n_res = ~(res) & 0b1

        result = (res << CHNL_OFFSET[channel]) | (n_res << CHNL_OFFSET[channel]+1)
        
        dut._log.info(f"{A=} | {B=} = {result:02b}")
        dut._log.info(f"{CHNL_OFFSET[channel]=}")
        
        dut.ui_in.value = check << CHNL_OFFSET[channel]
        await ClockCycles(dut.clk, 1)
        dut._log.info(f"{dut.uo_out.value=}")
        assert int(dut.uo_out.value) & (0b11 << CHNL_OFFSET[channel]) == (result << CHNL_OFFSET[channel])

# @cocotb.test()
async def testXOR(dut):
    channel = 0
    dut._log.info(f"Testing CH{channel} XOR")

    clock = Clock(dut.clk, 10, unit='us')
    cocotb.start_soon(clock.start())

    await reset(dut)
    # Set output enable to always on
    dut.uio_in.value = 0b11110000

    await ClockCycles(dut.clk, 1)
    
    await setChannelFunctionFromReset(dut, channel, 'XOR')

    # Input incrementer
    for check in range(4):
        value = f"{check:02b}"
        A = int(value[-1])
        B = int(value[ 0])
        res = A ^ B
        n_res = ~(res) & 0b1
        
        result = (res << CHNL_OFFSET[channel]) | (n_res << CHNL_OFFSET[channel]+1)
        
        dut._log.info(f"{A=} ^ {B=} = {result:02b}")
        dut._log.info(f"{CHNL_OFFSET[channel]=}")
        
        dut.ui_in.value = check << CHNL_OFFSET[channel]
        await ClockCycles(dut.clk, 1)
        dut._log.info(f"{dut.uo_out.value[0]=}")
        assert int(dut.uo_out.value) & (0b11 << CHNL_OFFSET[channel]) == (result << CHNL_OFFSET[channel])
