`default_nettype none

module chi(
    input  [1599:0] state_in1 ,
    input  [1599:0] state_out1 
);

  genvar x, y;
  wire [63:0] s_xp_1, s_xp_2;
  generate
    for(y=0;y<5;y=y+1) begin : L1
      for(x=0;x<5;x=x+1) begin : L2
        assign s_xp_1 = state_in1[64*(x + 5*y) +: 64];
        assign s_xp_2 = state_in1[64*((x+2)%5 + 5*y) +: 64];

        assign state_out1[64*(x + 5*y) + 0+: 64] =
          s_xp_1 ^ (~state_in1[64*((x+1)%5 + 5*y) +: 64] & s_xp_2);
      end
    end
  endgenerate

endmodule
