// Copyright (c) 2026 The kirimasim-bench Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
//
// The UVM cases of W3 (docs/notes/uvm-proposal.md, stage 1). They are in one
// file, so that a simulator that compiles the UVM library compiles it once;
// +UVM_TESTNAME=<case> chooses a case and +n=<count> its amount of work.
//
// The stimulus comes from the generator "step" below, never from randomize or
// $urandom, because two simulators draw different values from the same seed.
// Only uvm_rand calls randomize, and its line has no value that was drawn.
// Each case prints one line: "<case> n=<count> <what it saw> errors=<count of
// UVM_ERROR and UVM_FATAL>".

interface bus_if (input logic clk);
  logic        rst_n = 1'b0;
  logic        valid = 1'b0;
  logic        write = 1'b0;
  logic [7:0]  addr  = '0;
  logic [31:0] wdata = '0;
  logic [31:0] rdata;
endinterface

// 256 words; a read answers on the clock edge that takes the request.
module regfile (bus_if bus);
  logic [31:0] mem [256];

  always_ff @(posedge bus.clk)
    if (!bus.rst_n) begin
      for (int i = 0; i < 256; i++) mem[i] <= '0;
      bus.rdata <= '0;
    end else if (bus.valid) begin
      if (bus.write) mem[bus.addr] <= bus.wdata;
      else bus.rdata <= mem[bus.addr];
    end
endmodule

package bench_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"

  int unsigned n;  // the count of +n

  // Marsaglia's xorshift with 32 bits of state.
  function automatic bit [31:0] step(bit [31:0] x);
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    return x;
  endfunction

  // Lets time advance after every hundredth unit of a loop that has nothing to
  // wait for: a simulator may stop a process that runs for long in no time.
  task automatic breathe(int unsigned unit);
    if (unit % 100 == 99) #1;
  endtask

  // Folds a value into a hash; the order of the values changes the result.
  function automatic bit [31:0] mix(bit [31:0] hash, bit [31:0] value);
    return {hash[26:0], hash[31:27]} ^ value ^ 32'h9e37_79b9;
  endfunction

  class bench_item extends uvm_sequence_item;
    rand bit        write;
    rand bit [7:0]  addr;
    rand bit [31:0] data;

    constraint c_write {write dist {1 := 3, 0 := 1};}
    constraint c_addr  {addr inside {[8'h10 : 8'hef]};}
    constraint c_align {data[1:0] == 2'b00;}
    constraint c_range {data < 32'h8000_0000;}

    `uvm_object_utils_begin(bench_item)
      `uvm_field_int(write, UVM_ALL_ON)
      `uvm_field_int(addr, UVM_ALL_ON)
      `uvm_field_int(data, UVM_ALL_ON)
    `uvm_object_utils_end

    function new(string name = "bench_item");
      super.new(name);
    endfunction
  endclass

  // The environment of uvm_bus and uvm_ral.

  class bus_sequence extends uvm_sequence #(bench_item);
    `uvm_object_utils(bus_sequence)

    function new(string name = "bus_sequence");
      super.new(name);
    endfunction

    task body();
      bit [31:0] x = 32'h1234_5678;
      repeat (n) begin
        req = bench_item::type_id::create("req");
        start_item(req);
        x = step(x);
        req.write = x[0];
        req.addr = x[15:8];
        x = step(x);
        req.data = x;
        finish_item(req);
      end
    endtask
  endclass

  class bus_driver extends uvm_driver #(bench_item);
    `uvm_component_utils(bus_driver)
    virtual bus_if vif;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if (!uvm_config_db#(virtual bus_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no bus interface")
    endfunction

    task run_phase(uvm_phase phase);
      wait (vif.rst_n);
      forever begin
        seq_item_port.get_next_item(req);
        @(negedge vif.clk);
        vif.valid = 1'b1;
        vif.write = req.write;
        vif.addr  = req.addr;
        vif.wdata = req.data;
        @(negedge vif.clk);
        vif.valid = 1'b0;
        if (!req.write) req.data = vif.rdata;
        seq_item_port.item_done();
      end
    endtask
  endclass

  class bus_monitor extends uvm_monitor;
    `uvm_component_utils(bus_monitor)
    virtual bus_if vif;
    uvm_analysis_port #(bench_item) ap;

    function new(string name, uvm_component parent);
      super.new(name, parent);
      ap = new("ap", this);
    endfunction

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if (!uvm_config_db#(virtual bus_if)::get(this, "", "vif", vif)) `uvm_fatal("NOVIF", "no bus interface")
    endfunction

    task run_phase(uvm_phase phase);
      forever begin
        @(posedge vif.clk);
        if (vif.rst_n && vif.valid) begin
          bench_item seen = bench_item::type_id::create("seen");
          seen.write = vif.write;
          seen.addr  = vif.addr;
          seen.data  = vif.wdata;
          @(negedge vif.clk);
          if (!seen.write) seen.data = vif.rdata;
          ap.write(seen);
        end
      end
    endtask
  endclass

  class bus_scoreboard extends uvm_subscriber #(bench_item);
    `uvm_component_utils(bus_scoreboard)
    bit [31:0] model[bit [7:0]];
    int unsigned seen, bad;
    bit [31:0] hash;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    function void write(bench_item t);
      bench_item expected = bench_item::type_id::create("expected");
      expected.copy(t);
      if (t.write) model[t.addr] = t.data;
      else begin
        expected.data = model.exists(t.addr) ? model[t.addr] : '0;
        if (!expected.compare(t)) bad++;
      end
      seen++;
      hash = mix(hash, {23'b0, t.write, t.addr});
      hash = mix(hash, t.data);
    endfunction
  endclass

  class bus_env extends uvm_env;
    `uvm_component_utils(bus_env)
    uvm_sequencer #(bench_item) sequencer;
    bus_driver driver;
    bus_monitor monitor;
    bus_scoreboard scoreboard;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      sequencer  = uvm_sequencer#(bench_item)::type_id::create("sequencer", this);
      driver     = bus_driver::type_id::create("driver", this);
      monitor    = bus_monitor::type_id::create("monitor", this);
      scoreboard = bus_scoreboard::type_id::create("scoreboard", this);
    endfunction

    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      driver.seq_item_port.connect(sequencer.seq_item_export);
      monitor.ap.connect(scoreboard.analysis_export);
    endfunction

    function string result();
      return $sformatf("seen=%0d bad=%0d hash=%h time=%0t ", scoreboard.seen, scoreboard.bad, scoreboard.hash,
                       $time);
    endfunction
  endclass

  // The register model of uvm_ral: 64 registers of one field.

  class bench_reg extends uvm_reg;
    `uvm_object_utils(bench_reg)
    uvm_reg_field value;

    function new(string name = "bench_reg");
      super.new(name, 32, UVM_NO_COVERAGE);
    endfunction

    virtual function void build();
      value = uvm_reg_field::type_id::create("value");
      value.configure(this, 32, 0, "RW", 0, 0, 1, 0, 1);
    endfunction
  endclass

  class bench_block extends uvm_reg_block;
    `uvm_object_utils(bench_block)
    bench_reg regs[64];

    function new(string name = "bench_block");
      super.new(name, UVM_NO_COVERAGE);
    endfunction

    virtual function void build();
      default_map = create_map("map", 0, 4, UVM_LITTLE_ENDIAN, 1);
      foreach (regs[i]) begin
        regs[i] = bench_reg::type_id::create($sformatf("r%0d", i));
        regs[i].configure(this);
        regs[i].build();
        default_map.add_reg(regs[i], 4 * i, "RW");
      end
      lock_model();
    endfunction
  endclass

  class bench_adapter extends uvm_reg_adapter;
    `uvm_object_utils(bench_adapter)

    function new(string name = "bench_adapter");
      super.new(name);
    endfunction

    virtual function uvm_sequence_item reg2bus(const ref uvm_reg_bus_op rw);
      bench_item item = bench_item::type_id::create("item");
      item.write = rw.kind == UVM_WRITE;
      item.addr  = rw.addr[9:2];
      item.data  = rw.data;
      return item;
    endfunction

    virtual function void bus2reg(uvm_sequence_item bus_item, ref uvm_reg_bus_op rw);
      bench_item item;
      if (!$cast(item, bus_item)) `uvm_fatal("CAST", "not a bench_item")
      rw.kind   = item.write ? UVM_WRITE : UVM_READ;
      rw.addr   = {item.addr, 2'b00};
      rw.data   = item.data;
      rw.status = UVM_IS_OK;
    endfunction
  endclass

  // The cases. Each is a test, so that +UVM_TESTNAME chooses it.

  virtual class bench_test extends uvm_test;
    string result;  // what the case saw, with a space at its end

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    function void report_phase(uvm_phase phase);
      uvm_report_server server = uvm_report_server::get_server();
      super.report_phase(phase);
      $display("%s n=%0d %serrors=%0d", get_type_name(), n, result,
               server.get_severity_count(UVM_ERROR) + server.get_severity_count(UVM_FATAL));
    endfunction
  endclass

  // The library, run_test and the phases, and nothing else.
  class uvm_empty extends bench_test;
    `uvm_component_utils(uvm_empty)

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
  endclass

  // One unit: a transfer from the sequence through the design to the scoreboard.
  class uvm_bus extends bench_test;
    `uvm_component_utils(uvm_bus)
    bus_env env;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env = bus_env::type_id::create("env", this);
    endfunction

    task run_phase(uvm_phase phase);
      bus_sequence stimulus = bus_sequence::type_id::create("stimulus");
      phase.raise_objection(this);
      stimulus.start(env.sequencer);
      #20;
      phase.drop_objection(this);
    endtask

    function void check_phase(uvm_phase phase);
      super.check_phase(phase);
      result = env.result();
    endfunction
  endclass

  // One unit: a read or a write of a register, through the map and the adapter.
  class uvm_ral extends uvm_bus;
    `uvm_component_utils(uvm_ral)
    bench_block model;
    bench_adapter adapter;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      model = bench_block::type_id::create("model");
      model.build();
      adapter = bench_adapter::type_id::create("adapter");
    endfunction

    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      model.default_map.set_sequencer(env.sequencer, adapter);
      model.default_map.set_auto_predict(1);
    endfunction

    task run_phase(uvm_phase phase);
      bit [31:0] x = 32'd99;
      uvm_status_e status;
      uvm_reg_data_t data;
      phase.raise_objection(this);
      for (int unsigned i = 0; i < n; i++) begin
        x = step(x);
        if (x[0]) model.regs[x[13:8]].write(status, x);
        else model.regs[x[13:8]].read(status, data);
        if (status != UVM_IS_OK) `uvm_error("STATUS", "a register access failed")
      end
      #20;
      phase.drop_objection(this);
    endtask
  endclass

  // One unit: a lookup of an integer among 32 settings with wildcards; half of the lookups find nothing.
  class uvm_config extends bench_test;
    `uvm_component_utils(uvm_config)

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    task run_phase(uvm_phase phase);
      bit [31:0] x = 32'd1;
      bit [31:0] hash = '0;
      int value;
      phase.raise_objection(this);
      for (int i = 0; i < 32; i++) uvm_config_db#(int)::set(this, $sformatf("part%0d.*", i), "value", i);
      for (int unsigned i = 0; i < n; i++) begin
        x = step(x);
        if (uvm_config_db#(int)::get(this, $sformatf("part%0d.leaf", x[5:0]), "value", value)) hash = mix(hash, value);
        else hash = mix(hash, 32'd99);
        breathe(i);
      end
      phase.drop_objection(this);
      result = $sformatf("hash=%h ", hash);
    endtask
  endclass

  // One unit: two objects from the factory, and a copy, a pack, an unpack and a compare.
  class uvm_objects extends bench_test;
    `uvm_component_utils(uvm_objects)

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    task run_phase(uvm_phase phase);
      bit [31:0] x = 32'd7;
      bit [31:0] hash = '0;
      bench_item a, b;
      bit bits[];
      phase.raise_objection(this);
      for (int unsigned i = 0; i < n; i++) begin
        a = bench_item::type_id::create("a");
        b = bench_item::type_id::create("b");
        x = step(x);
        a.write = x[0];
        a.addr = x[9:2];
        x = step(x);
        a.data = x;
        b.copy(a);
        void'(a.pack(bits));
        void'(b.unpack(bits));
        if (!a.compare(b)) `uvm_error("COMPARE", "the copy differs")
        hash = mix(hash, b.data ^ bits.size());
        breathe(i);
      end
      phase.drop_objection(this);
      result = $sformatf("hash=%h ", hash);
    endtask
  endclass

  // One unit: a message that the verbosity filters out; after every tenth, one that is printed.
  class uvm_reports extends bench_test;
    `uvm_component_utils(uvm_reports)

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      for (int unsigned i = 0; i < n; i++) begin
        `uvm_info("QUIET", $sformatf("message %0d", i), UVM_HIGH)
        if (i % 10 == 9) `uvm_info("PRINTED", $sformatf("message %0d", i), UVM_LOW)
        breathe(i);
      end
      phase.drop_objection(this);
      result = $sformatf("printed=%0d ", uvm_report_server::get_server().get_id_count("PRINTED"));
    endtask
  endclass

  // One unit: a call of randomize. The constraints are checked again here, and the values are not printed.
  class uvm_rand extends bench_test;
    `uvm_component_utils(uvm_rand)

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    task run_phase(uvm_phase phase);
      bench_item item = bench_item::type_id::create("item");
      int unsigned met = 0;
      phase.raise_objection(this);
      for (int unsigned i = 0; i < n; i++) begin
        if (item.randomize() && item.addr >= 8'h10 && item.addr <= 8'hef && item.data[1:0] == 2'b00 && !item.data[31])
          met++;
        breathe(i);
      end
      phase.drop_objection(this);
      result = $sformatf("met=%0d ", met);
    endtask
  endclass
endpackage

module uvm_cases;
  import uvm_pkg::*;
  import bench_pkg::*;

  logic clk = 1'b0;
  always #5 clk = ~clk;

  bus_if bus (clk);
  regfile dut (bus);

  initial begin
    repeat (2) @(negedge clk);
    bus.rst_n = 1'b1;
  end

  initial begin
    if (!$value$plusargs("n=%d", n)) n = 1;
    uvm_config_db#(virtual bus_if)::set(null, "*", "vif", bus);
    run_test();
  end
endmodule
