/*
 * Copyright (c) 2024 venomboss985
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

  module DFF (
    input wire data,
    input wire store,
    input wire nrst,
    output reg q
  );
    // Data flip-flop logic
    always @ (posedge store or negedge nrst) begin
      if (~nrst) q <= 0;
      else q <= data;
    end
  endmodule

  module ShiftReg8 (
    input wire in,    // Data in
    input wire we,    // Write enable
    input wire nrst,  // Reset
    output reg out    // Data out (buffered)
  );
    wire [7:0] q8;

    // 8-bit register
    DFF dff0 (.data(in),    .store(we), .nrst(nrst), .q(q8[0]));
    DFF dff1 (.data(q8[0]), .store(we), .nrst(nrst), .q(q8[1]));
    DFF dff2 (.data(q8[1]), .store(we), .nrst(nrst), .q(q8[2]));
    DFF dff3 (.data(q8[2]), .store(we), .nrst(nrst), .q(q8[3]));
    DFF dff4 (.data(q8[3]), .store(we), .nrst(nrst), .q(q8[4]));
    DFF dff5 (.data(q8[4]), .store(we), .nrst(nrst), .q(q8[5]));
    DFF dff6 (.data(q8[5]), .store(we), .nrst(nrst), .q(q8[6]));
    DFF dff7 (.data(q8[6]), .store(we), .nrst(nrst), .q(q8[7]));

    always @ (posedge we or negedge nrst) begin
      if (~nrst) out = 0;
      else out = q8[7];
    end
  endmodule

  module Gate (
    input  wire a_in, // A input
    input  wire b_in, // B input
    input  wire ctrl, // Control line
    input  wire oe,   // Output enable
    input  wire nrst, // Channel reset
    output wire out,  // Output
    output wire nout  // Not output
  );
    // Define internal wires and registers
    wire shreg_in, shreg_we, shreg_out;
    reg [1:0] mode;
    reg _out;

    // Instantiate 8-bit shift register
    ShiftReg8 sr (
      .in(shreg_in),
      .we(shreg_we),
      .nrst(nrst),
      .out(shreg_out)
    );

    // Update the out_buf register with correct function (default case not needed)
    always @ (*) begin
      case (mode)
        0: _out = a_in & b_in;
        1: _out = a_in | b_in;
        2: _out = a_in ^ b_in;
        3: _out = shreg_out;
      endcase
    end

    // Reset and control pin increment logic
    always @ (negedge nrst or posedge ctrl) begin
      if (~nrst) begin
        mode = 0;
      end else if (ctrl) begin
        mode += 1;
      end
    end

    // Set shift register inputs if in REG mode
    assign shreg_in = (mode == 3) ? a_in : 0;
    assign shreg_we = (mode == 3) ? b_in : 0;

    // Output from channel only if output enable is HIGH
    assign out  =  _out & oe;
    assign nout = ~_out & oe;
  endmodule


module tt_um_polygate (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  // Channel 0
  Gate ch0 (
    .a_in(ui_in[0]),
    .b_in(ui_in[1]),
    .ctrl(uio_in[0]),
    .oe(uio_in[4]),
    .nrst(rst_n),
    .out(uo_out[0]),
    .nout(uo_out[1])
  );

  // Channel 1
  Gate ch1 (
    .a_in(ui_in[2]),
    .b_in(ui_in[3]),
    .ctrl(uio_in[1]),
    .oe(uio_in[5]),
    .nrst(rst_n),
    .out(uo_out[2]),
    .nout(uo_out[3])
  );

  // Channel 2
  Gate ch2 (
    .a_in(ui_in[4]),
    .b_in(ui_in[5]),
    .ctrl(uio_in[2]),
    .oe(uio_in[6]),
    .nrst(rst_n),
    .out(uo_out[4]),
    .nout(uo_out[5])
  );

  // Channel 3
  Gate ch3 (
    .a_in(ui_in[6]),
    .b_in(ui_in[7]),
    .ctrl(uio_in[3]),
    .oe(uio_in[7]),
    .nrst(rst_n),
    .out(uo_out[6]),
    .nout(uo_out[7])
  );


  // Set bidirectional pins to inputs for later use
  assign uio_out[7:0] = 0;
  assign uio_oe[7:0] = 0;

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, clk, rst_n, 1'b0};

endmodule
