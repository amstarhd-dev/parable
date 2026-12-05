* 1958 foldout audio path. The runner supplies its relay contacts, load and HT.
* G1 source is selected externally. Monitoring is at tap 11; AVC is at tap 12.
R_W1 g1 bias 200k
R_W2 k1 0 3k
R_W3 first_ht a1 250k
R_W4 ht first_ht 25k
R_W5 g2 bias 1meg
R_W6 k2 0 3k
R_W7 bias detector {w7}
R_W8 rec_tap rectify 2k
R_W9 ht a2 250k
R_W10 g3 0 1meg
R_W11 k3 0 300
R_W12 rec_tap emphasis 800
R_W23 detector 0 500k
R_W20_H pot_top wiper {500k*(1-wiper)}
R_W20_L wiper 0 {500k*wiper}

C_C1 a1 0 100p
C_C2 k1 0 25u
C_C3 first_ht 0 8u
C_C4 a1 pot_top 2.5n
C_C5 wiper g2 1n
C_C6 k2 0 25u
C_C7 a2 0 100p
C_C8 a2 g3 2.5n
C_C10 k3 0 25u
C_C12 bias 0 0.5u
C_C13 detector 0 0.5u
C_C14 rectify 0 25n
C_C15 rec_tap emphasis 250n
C_C16 emphasis head_bus 10n
R_SP1 emphasis trap_coil {trap_dcr}
L_SP1 trap_coil head_bus {1/((6.28318530718*40000)^2*10n)}

D_GR1 detector rectify GE_PROXY
.model GE_PROXY D(Is={ge_is} N=1.4 Rs=20 Cjo=1p)

V_IA1 a1 p1 0
V_IK1 kc1 k1 0
V_IA2 a2 p2 0
V_IK2 kc2 k2 0
V_IA3 a3 p3 0
V_IK3 kc3 k3 0
X_RO1I p1 g1 kc1 triode mu=100 ip=1.2m gm=1.6m gp=1.7p gk=1.5p
X_RO1II p2 g2 kc2 triode mu=100 ip=1.2m gm=1.6m gp=1.7p gk=1.5p
X_RO2I p3 g3 kc3 triode mu=60 ip=10m gm=5.5m gp=1.45p gk=2.5p

* Three coupled sections, two in series on the same grounded secondary.
R_TR3P ht tr3_ht {tr3_dcr}
L_TR3P tr3_ht a3 {tr3_lp}
L_TR3L mon_coil 0 {tr3_lp/mon_ratio^2}
L_TR3H rec_coil mon_coil {tr3_lp*(1/rec_ratio-1/mon_ratio)^2}
K_TR3 L_TR3P L_TR3L L_TR3H {tr3_k}
R_TR3L mon_coil mon_tap {mon_dcr}
R_TR3H rec_coil rec_tap {rec_dcr}

* Published typical Ia, gm and mu at Va=250 V/Vg about -2 V set the
* local 3/2-power law. Plate knee and grid-current shape are hypotheses.
.subckt triode p g k params: mu=100 ip=1.2m gm=1.6m gp=1.7p gk=1.5p
.param e0={1.5*ip/gm} offset={e0-250/mu+2}
B_PLATE p k I={ip*(max(V(g,k)+max(V(p,k),0)/mu+offset,0)/e0)^1.5*1.02*max(V(p,k),0)/(5+max(V(p,k),0))}
R_GRID g gi {grid_rs}
D_GRID gi gd GRID_PROXY
V_GRID gd k -2.19
.model GRID_PROXY D(Is=1e-14 N=2)
* Diode offset makes the illustrative grid onset ~0.3uA at -1.3 V.
* The offset and fitted point define a surrogate, with uncertain forward slope.
C_GP g p {gp}
C_GK g k {gk}
.ends triode
