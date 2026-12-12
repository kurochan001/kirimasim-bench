// Copyright (c) 2026 The kirimasim-bench Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
//
// The cycle counter of W4 (docs/notes/rtlmeter-proposal.md, P6). Every top
// module of RTLMeter includes __rtlmeter_top_include.vh, which instantiates a
// module of this name. RTLMeter's own module reaches the main clock through a
// $root path, which Icarus Verilog does not accept. This one reaches it by
// the plain hierarchical name given as the macro __RTLMETER_MAIN_CLOCK, such
// as tb.clk, and prints the count of its rising edges when the simulation
// ends.
module __rtlmeter_utils;
  longint unsigned cycles = 0;

  always @(posedge `__RTLMETER_MAIN_CLOCK) cycles = cycles + 1;

  final begin
    $display("rtlmeter_cycles %0d", cycles);
  end
endmodule
