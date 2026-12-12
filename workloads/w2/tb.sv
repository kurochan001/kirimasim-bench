// Copyright (c) 2026 The kirimasim-bench Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
//
// A small Ibex testbench for the M2b workload (docs/notes/m2b-proposal.md).
// It loads a 32-bit-word $readmemh image at 0x00100000; the core's first
// fetch is 0x00100080. It passes +n to the firmware at 0x0002000c, prints
// the firmware's bytes from 0x00020000, and ends on the exit write to
// 0x00020004.
//
// Both memory ports grant each request at once and answer it on the next
// clock: one answer for each request, so that the core gets back every word
// it asked for. (Before 2026-12-12 the ports answered only every other clock
// while granting every request, and the core lost instructions: see
// workloads/w2/README.md.)

`timescale 1ns/1ps

// The RTL snapshot carries a Xilinx clock-gate wrapper. A small behavioural
// stub keeps the same enable behaviour without a vendor library.
module BUFGCE(input wire I, input wire CE, output wire O);
  assign O = I & CE;
endmodule

module top;
  reg clk = 1'b0;
  reg rst_ni = 1'b0;
  reg [31:0] cycle = 32'b0;
  reg [31:0] cycle_limit = 32'd1000000;
  reg [31:0] work_count = 32'd1;
  reg [1023:0] image_file;

  reg [31:0] mem [0:65535];
  reg instr_rvalid_i = 1'b0;
  reg [31:0] instr_rdata_i = 32'b0;
  reg data_rvalid_i = 1'b0;
  reg [31:0] data_rdata_i = 32'b0;

  wire instr_req_o;
  wire [31:0] instr_addr_o;
  wire data_req_o;
  wire data_we_o;
  wire [3:0] data_be_o;
  wire [31:0] data_addr_o;
  wire [31:0] data_wdata_o;

  integer i;

  ibex_core #(
    .RV32M(0),
    .PMPEnable(1'b0),
    .ICache(1'b0),
    .BranchPredictor(1'b0),
    .DbgTriggerEn(1'b0)
  ) core (
    .clk_i(clk),
    .rst_ni(rst_ni),
    .test_en_i(1'b0),
    .hart_id_i(32'b0),
    .boot_addr_i(32'h00100000),
    .instr_req_o(instr_req_o),
    .instr_gnt_i(1'b1),
    .instr_rvalid_i(instr_rvalid_i),
    .instr_addr_o(instr_addr_o),
    .instr_rdata_i(instr_rdata_i),
    .instr_err_i(1'b0),
    .data_req_o(data_req_o),
    .data_gnt_i(1'b1),
    .data_rvalid_i(data_rvalid_i),
    .data_we_o(data_we_o),
    .data_be_o(data_be_o),
    .data_addr_o(data_addr_o),
    .data_wdata_o(data_wdata_o),
    .data_rdata_i(data_rdata_i),
    .data_err_i(1'b0),
    .irq_software_i(1'b0),
    .irq_timer_i(1'b0),
    .irq_external_i(1'b0),
    .irq_fast_i(15'b0),
    .irq_nm_i(1'b0),
    .debug_req_i(1'b0),
    .fetch_enable_i(1'b1),
    .alert_minor_o(),
    .alert_major_o(),
    .core_sleep_o()
  );

  always #5 clk = ~clk;

  initial begin
    if (!$value$plusargs("image=%s", image_file)) begin
      image_file = "ram.hex";
    end
    if (!$value$plusargs("cycles=%d", cycle_limit)) begin
      cycle_limit = 32'd1000000;
    end
    if (!$value$plusargs("n=%d", work_count)) begin
      work_count = 32'd1;
    end
    $readmemh(image_file, mem);
    repeat (4) @(posedge clk);
    rst_ni = 1'b1;
  end

  always @(posedge clk) begin
    cycle <= cycle + 1'b1;
    if (cycle >= cycle_limit) begin
      $display("cycle-limit %0d pc=%08x", cycle, instr_addr_o);
      $finish;
    end
  end

  always @(posedge clk) begin
    if (!rst_ni) begin
      instr_rvalid_i <= 1'b0;
    end else begin
      instr_rvalid_i <= instr_req_o;
      if (instr_req_o) begin
        instr_rdata_i <= mem[(instr_addr_o - 32'h00100000) >> 2];
      end
    end
  end

  always @(posedge clk) begin
    if (!rst_ni) begin
      data_rvalid_i <= 1'b0;
    end else begin
      data_rvalid_i <= data_req_o;
      if (data_req_o && data_we_o) begin
        if (data_addr_o == 32'h00020000) begin
          $write("%c", data_wdata_o[7:0]);
        end else if (data_addr_o == 32'h00020004) begin
          $display("firmware exit %0d cycles %0d", data_wdata_o, cycle);
          $finish;
        end else if (data_addr_o >= 32'h00100000 && data_addr_o < 32'h00140000) begin
          for (i = 0; i < 4; i = i + 1) begin
            if (data_be_o[i]) begin
              mem[(data_addr_o - 32'h00100000) >> 2][i*8 +: 8] <= data_wdata_o[i*8 +: 8];
            end
          end
        end
      end else if (data_req_o) begin
        if (data_addr_o == 32'h00020008) begin
          data_rdata_i <= cycle;
        end else if (data_addr_o == 32'h0002000c) begin
          data_rdata_i <= work_count;
        end else if (data_addr_o >= 32'h00100000 && data_addr_o < 32'h00140000) begin
          data_rdata_i <= mem[(data_addr_o - 32'h00100000) >> 2];
        end else begin
          data_rdata_i <= 32'b0;
        end
      end
    end
  end
endmodule
