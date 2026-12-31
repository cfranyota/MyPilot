#include "pose.h"

namespace {
#define DIM 18
#define EDIM 18
#define MEDIM 18
typedef void (*Hfun)(double *, double *, double *);
const static double MAHA_THRESH_4 = 7.814727903251177;
const static double MAHA_THRESH_10 = 7.814727903251177;
const static double MAHA_THRESH_13 = 7.814727903251177;
const static double MAHA_THRESH_14 = 7.814727903251177;

/******************************************************************************
 *                      Code generated with SymPy 1.14.0                      *
 *                                                                            *
 *              See http://www.sympy.org/ for more information.               *
 *                                                                            *
 *                         This file is part of 'ekf'                         *
 ******************************************************************************/
void err_fun(double *nom_x, double *delta_x, double *out_7703134017512807477) {
   out_7703134017512807477[0] = delta_x[0] + nom_x[0];
   out_7703134017512807477[1] = delta_x[1] + nom_x[1];
   out_7703134017512807477[2] = delta_x[2] + nom_x[2];
   out_7703134017512807477[3] = delta_x[3] + nom_x[3];
   out_7703134017512807477[4] = delta_x[4] + nom_x[4];
   out_7703134017512807477[5] = delta_x[5] + nom_x[5];
   out_7703134017512807477[6] = delta_x[6] + nom_x[6];
   out_7703134017512807477[7] = delta_x[7] + nom_x[7];
   out_7703134017512807477[8] = delta_x[8] + nom_x[8];
   out_7703134017512807477[9] = delta_x[9] + nom_x[9];
   out_7703134017512807477[10] = delta_x[10] + nom_x[10];
   out_7703134017512807477[11] = delta_x[11] + nom_x[11];
   out_7703134017512807477[12] = delta_x[12] + nom_x[12];
   out_7703134017512807477[13] = delta_x[13] + nom_x[13];
   out_7703134017512807477[14] = delta_x[14] + nom_x[14];
   out_7703134017512807477[15] = delta_x[15] + nom_x[15];
   out_7703134017512807477[16] = delta_x[16] + nom_x[16];
   out_7703134017512807477[17] = delta_x[17] + nom_x[17];
}
void inv_err_fun(double *nom_x, double *true_x, double *out_3475276611722761554) {
   out_3475276611722761554[0] = -nom_x[0] + true_x[0];
   out_3475276611722761554[1] = -nom_x[1] + true_x[1];
   out_3475276611722761554[2] = -nom_x[2] + true_x[2];
   out_3475276611722761554[3] = -nom_x[3] + true_x[3];
   out_3475276611722761554[4] = -nom_x[4] + true_x[4];
   out_3475276611722761554[5] = -nom_x[5] + true_x[5];
   out_3475276611722761554[6] = -nom_x[6] + true_x[6];
   out_3475276611722761554[7] = -nom_x[7] + true_x[7];
   out_3475276611722761554[8] = -nom_x[8] + true_x[8];
   out_3475276611722761554[9] = -nom_x[9] + true_x[9];
   out_3475276611722761554[10] = -nom_x[10] + true_x[10];
   out_3475276611722761554[11] = -nom_x[11] + true_x[11];
   out_3475276611722761554[12] = -nom_x[12] + true_x[12];
   out_3475276611722761554[13] = -nom_x[13] + true_x[13];
   out_3475276611722761554[14] = -nom_x[14] + true_x[14];
   out_3475276611722761554[15] = -nom_x[15] + true_x[15];
   out_3475276611722761554[16] = -nom_x[16] + true_x[16];
   out_3475276611722761554[17] = -nom_x[17] + true_x[17];
}
void H_mod_fun(double *state, double *out_7163621179948587032) {
   out_7163621179948587032[0] = 1.0;
   out_7163621179948587032[1] = 0.0;
   out_7163621179948587032[2] = 0.0;
   out_7163621179948587032[3] = 0.0;
   out_7163621179948587032[4] = 0.0;
   out_7163621179948587032[5] = 0.0;
   out_7163621179948587032[6] = 0.0;
   out_7163621179948587032[7] = 0.0;
   out_7163621179948587032[8] = 0.0;
   out_7163621179948587032[9] = 0.0;
   out_7163621179948587032[10] = 0.0;
   out_7163621179948587032[11] = 0.0;
   out_7163621179948587032[12] = 0.0;
   out_7163621179948587032[13] = 0.0;
   out_7163621179948587032[14] = 0.0;
   out_7163621179948587032[15] = 0.0;
   out_7163621179948587032[16] = 0.0;
   out_7163621179948587032[17] = 0.0;
   out_7163621179948587032[18] = 0.0;
   out_7163621179948587032[19] = 1.0;
   out_7163621179948587032[20] = 0.0;
   out_7163621179948587032[21] = 0.0;
   out_7163621179948587032[22] = 0.0;
   out_7163621179948587032[23] = 0.0;
   out_7163621179948587032[24] = 0.0;
   out_7163621179948587032[25] = 0.0;
   out_7163621179948587032[26] = 0.0;
   out_7163621179948587032[27] = 0.0;
   out_7163621179948587032[28] = 0.0;
   out_7163621179948587032[29] = 0.0;
   out_7163621179948587032[30] = 0.0;
   out_7163621179948587032[31] = 0.0;
   out_7163621179948587032[32] = 0.0;
   out_7163621179948587032[33] = 0.0;
   out_7163621179948587032[34] = 0.0;
   out_7163621179948587032[35] = 0.0;
   out_7163621179948587032[36] = 0.0;
   out_7163621179948587032[37] = 0.0;
   out_7163621179948587032[38] = 1.0;
   out_7163621179948587032[39] = 0.0;
   out_7163621179948587032[40] = 0.0;
   out_7163621179948587032[41] = 0.0;
   out_7163621179948587032[42] = 0.0;
   out_7163621179948587032[43] = 0.0;
   out_7163621179948587032[44] = 0.0;
   out_7163621179948587032[45] = 0.0;
   out_7163621179948587032[46] = 0.0;
   out_7163621179948587032[47] = 0.0;
   out_7163621179948587032[48] = 0.0;
   out_7163621179948587032[49] = 0.0;
   out_7163621179948587032[50] = 0.0;
   out_7163621179948587032[51] = 0.0;
   out_7163621179948587032[52] = 0.0;
   out_7163621179948587032[53] = 0.0;
   out_7163621179948587032[54] = 0.0;
   out_7163621179948587032[55] = 0.0;
   out_7163621179948587032[56] = 0.0;
   out_7163621179948587032[57] = 1.0;
   out_7163621179948587032[58] = 0.0;
   out_7163621179948587032[59] = 0.0;
   out_7163621179948587032[60] = 0.0;
   out_7163621179948587032[61] = 0.0;
   out_7163621179948587032[62] = 0.0;
   out_7163621179948587032[63] = 0.0;
   out_7163621179948587032[64] = 0.0;
   out_7163621179948587032[65] = 0.0;
   out_7163621179948587032[66] = 0.0;
   out_7163621179948587032[67] = 0.0;
   out_7163621179948587032[68] = 0.0;
   out_7163621179948587032[69] = 0.0;
   out_7163621179948587032[70] = 0.0;
   out_7163621179948587032[71] = 0.0;
   out_7163621179948587032[72] = 0.0;
   out_7163621179948587032[73] = 0.0;
   out_7163621179948587032[74] = 0.0;
   out_7163621179948587032[75] = 0.0;
   out_7163621179948587032[76] = 1.0;
   out_7163621179948587032[77] = 0.0;
   out_7163621179948587032[78] = 0.0;
   out_7163621179948587032[79] = 0.0;
   out_7163621179948587032[80] = 0.0;
   out_7163621179948587032[81] = 0.0;
   out_7163621179948587032[82] = 0.0;
   out_7163621179948587032[83] = 0.0;
   out_7163621179948587032[84] = 0.0;
   out_7163621179948587032[85] = 0.0;
   out_7163621179948587032[86] = 0.0;
   out_7163621179948587032[87] = 0.0;
   out_7163621179948587032[88] = 0.0;
   out_7163621179948587032[89] = 0.0;
   out_7163621179948587032[90] = 0.0;
   out_7163621179948587032[91] = 0.0;
   out_7163621179948587032[92] = 0.0;
   out_7163621179948587032[93] = 0.0;
   out_7163621179948587032[94] = 0.0;
   out_7163621179948587032[95] = 1.0;
   out_7163621179948587032[96] = 0.0;
   out_7163621179948587032[97] = 0.0;
   out_7163621179948587032[98] = 0.0;
   out_7163621179948587032[99] = 0.0;
   out_7163621179948587032[100] = 0.0;
   out_7163621179948587032[101] = 0.0;
   out_7163621179948587032[102] = 0.0;
   out_7163621179948587032[103] = 0.0;
   out_7163621179948587032[104] = 0.0;
   out_7163621179948587032[105] = 0.0;
   out_7163621179948587032[106] = 0.0;
   out_7163621179948587032[107] = 0.0;
   out_7163621179948587032[108] = 0.0;
   out_7163621179948587032[109] = 0.0;
   out_7163621179948587032[110] = 0.0;
   out_7163621179948587032[111] = 0.0;
   out_7163621179948587032[112] = 0.0;
   out_7163621179948587032[113] = 0.0;
   out_7163621179948587032[114] = 1.0;
   out_7163621179948587032[115] = 0.0;
   out_7163621179948587032[116] = 0.0;
   out_7163621179948587032[117] = 0.0;
   out_7163621179948587032[118] = 0.0;
   out_7163621179948587032[119] = 0.0;
   out_7163621179948587032[120] = 0.0;
   out_7163621179948587032[121] = 0.0;
   out_7163621179948587032[122] = 0.0;
   out_7163621179948587032[123] = 0.0;
   out_7163621179948587032[124] = 0.0;
   out_7163621179948587032[125] = 0.0;
   out_7163621179948587032[126] = 0.0;
   out_7163621179948587032[127] = 0.0;
   out_7163621179948587032[128] = 0.0;
   out_7163621179948587032[129] = 0.0;
   out_7163621179948587032[130] = 0.0;
   out_7163621179948587032[131] = 0.0;
   out_7163621179948587032[132] = 0.0;
   out_7163621179948587032[133] = 1.0;
   out_7163621179948587032[134] = 0.0;
   out_7163621179948587032[135] = 0.0;
   out_7163621179948587032[136] = 0.0;
   out_7163621179948587032[137] = 0.0;
   out_7163621179948587032[138] = 0.0;
   out_7163621179948587032[139] = 0.0;
   out_7163621179948587032[140] = 0.0;
   out_7163621179948587032[141] = 0.0;
   out_7163621179948587032[142] = 0.0;
   out_7163621179948587032[143] = 0.0;
   out_7163621179948587032[144] = 0.0;
   out_7163621179948587032[145] = 0.0;
   out_7163621179948587032[146] = 0.0;
   out_7163621179948587032[147] = 0.0;
   out_7163621179948587032[148] = 0.0;
   out_7163621179948587032[149] = 0.0;
   out_7163621179948587032[150] = 0.0;
   out_7163621179948587032[151] = 0.0;
   out_7163621179948587032[152] = 1.0;
   out_7163621179948587032[153] = 0.0;
   out_7163621179948587032[154] = 0.0;
   out_7163621179948587032[155] = 0.0;
   out_7163621179948587032[156] = 0.0;
   out_7163621179948587032[157] = 0.0;
   out_7163621179948587032[158] = 0.0;
   out_7163621179948587032[159] = 0.0;
   out_7163621179948587032[160] = 0.0;
   out_7163621179948587032[161] = 0.0;
   out_7163621179948587032[162] = 0.0;
   out_7163621179948587032[163] = 0.0;
   out_7163621179948587032[164] = 0.0;
   out_7163621179948587032[165] = 0.0;
   out_7163621179948587032[166] = 0.0;
   out_7163621179948587032[167] = 0.0;
   out_7163621179948587032[168] = 0.0;
   out_7163621179948587032[169] = 0.0;
   out_7163621179948587032[170] = 0.0;
   out_7163621179948587032[171] = 1.0;
   out_7163621179948587032[172] = 0.0;
   out_7163621179948587032[173] = 0.0;
   out_7163621179948587032[174] = 0.0;
   out_7163621179948587032[175] = 0.0;
   out_7163621179948587032[176] = 0.0;
   out_7163621179948587032[177] = 0.0;
   out_7163621179948587032[178] = 0.0;
   out_7163621179948587032[179] = 0.0;
   out_7163621179948587032[180] = 0.0;
   out_7163621179948587032[181] = 0.0;
   out_7163621179948587032[182] = 0.0;
   out_7163621179948587032[183] = 0.0;
   out_7163621179948587032[184] = 0.0;
   out_7163621179948587032[185] = 0.0;
   out_7163621179948587032[186] = 0.0;
   out_7163621179948587032[187] = 0.0;
   out_7163621179948587032[188] = 0.0;
   out_7163621179948587032[189] = 0.0;
   out_7163621179948587032[190] = 1.0;
   out_7163621179948587032[191] = 0.0;
   out_7163621179948587032[192] = 0.0;
   out_7163621179948587032[193] = 0.0;
   out_7163621179948587032[194] = 0.0;
   out_7163621179948587032[195] = 0.0;
   out_7163621179948587032[196] = 0.0;
   out_7163621179948587032[197] = 0.0;
   out_7163621179948587032[198] = 0.0;
   out_7163621179948587032[199] = 0.0;
   out_7163621179948587032[200] = 0.0;
   out_7163621179948587032[201] = 0.0;
   out_7163621179948587032[202] = 0.0;
   out_7163621179948587032[203] = 0.0;
   out_7163621179948587032[204] = 0.0;
   out_7163621179948587032[205] = 0.0;
   out_7163621179948587032[206] = 0.0;
   out_7163621179948587032[207] = 0.0;
   out_7163621179948587032[208] = 0.0;
   out_7163621179948587032[209] = 1.0;
   out_7163621179948587032[210] = 0.0;
   out_7163621179948587032[211] = 0.0;
   out_7163621179948587032[212] = 0.0;
   out_7163621179948587032[213] = 0.0;
   out_7163621179948587032[214] = 0.0;
   out_7163621179948587032[215] = 0.0;
   out_7163621179948587032[216] = 0.0;
   out_7163621179948587032[217] = 0.0;
   out_7163621179948587032[218] = 0.0;
   out_7163621179948587032[219] = 0.0;
   out_7163621179948587032[220] = 0.0;
   out_7163621179948587032[221] = 0.0;
   out_7163621179948587032[222] = 0.0;
   out_7163621179948587032[223] = 0.0;
   out_7163621179948587032[224] = 0.0;
   out_7163621179948587032[225] = 0.0;
   out_7163621179948587032[226] = 0.0;
   out_7163621179948587032[227] = 0.0;
   out_7163621179948587032[228] = 1.0;
   out_7163621179948587032[229] = 0.0;
   out_7163621179948587032[230] = 0.0;
   out_7163621179948587032[231] = 0.0;
   out_7163621179948587032[232] = 0.0;
   out_7163621179948587032[233] = 0.0;
   out_7163621179948587032[234] = 0.0;
   out_7163621179948587032[235] = 0.0;
   out_7163621179948587032[236] = 0.0;
   out_7163621179948587032[237] = 0.0;
   out_7163621179948587032[238] = 0.0;
   out_7163621179948587032[239] = 0.0;
   out_7163621179948587032[240] = 0.0;
   out_7163621179948587032[241] = 0.0;
   out_7163621179948587032[242] = 0.0;
   out_7163621179948587032[243] = 0.0;
   out_7163621179948587032[244] = 0.0;
   out_7163621179948587032[245] = 0.0;
   out_7163621179948587032[246] = 0.0;
   out_7163621179948587032[247] = 1.0;
   out_7163621179948587032[248] = 0.0;
   out_7163621179948587032[249] = 0.0;
   out_7163621179948587032[250] = 0.0;
   out_7163621179948587032[251] = 0.0;
   out_7163621179948587032[252] = 0.0;
   out_7163621179948587032[253] = 0.0;
   out_7163621179948587032[254] = 0.0;
   out_7163621179948587032[255] = 0.0;
   out_7163621179948587032[256] = 0.0;
   out_7163621179948587032[257] = 0.0;
   out_7163621179948587032[258] = 0.0;
   out_7163621179948587032[259] = 0.0;
   out_7163621179948587032[260] = 0.0;
   out_7163621179948587032[261] = 0.0;
   out_7163621179948587032[262] = 0.0;
   out_7163621179948587032[263] = 0.0;
   out_7163621179948587032[264] = 0.0;
   out_7163621179948587032[265] = 0.0;
   out_7163621179948587032[266] = 1.0;
   out_7163621179948587032[267] = 0.0;
   out_7163621179948587032[268] = 0.0;
   out_7163621179948587032[269] = 0.0;
   out_7163621179948587032[270] = 0.0;
   out_7163621179948587032[271] = 0.0;
   out_7163621179948587032[272] = 0.0;
   out_7163621179948587032[273] = 0.0;
   out_7163621179948587032[274] = 0.0;
   out_7163621179948587032[275] = 0.0;
   out_7163621179948587032[276] = 0.0;
   out_7163621179948587032[277] = 0.0;
   out_7163621179948587032[278] = 0.0;
   out_7163621179948587032[279] = 0.0;
   out_7163621179948587032[280] = 0.0;
   out_7163621179948587032[281] = 0.0;
   out_7163621179948587032[282] = 0.0;
   out_7163621179948587032[283] = 0.0;
   out_7163621179948587032[284] = 0.0;
   out_7163621179948587032[285] = 1.0;
   out_7163621179948587032[286] = 0.0;
   out_7163621179948587032[287] = 0.0;
   out_7163621179948587032[288] = 0.0;
   out_7163621179948587032[289] = 0.0;
   out_7163621179948587032[290] = 0.0;
   out_7163621179948587032[291] = 0.0;
   out_7163621179948587032[292] = 0.0;
   out_7163621179948587032[293] = 0.0;
   out_7163621179948587032[294] = 0.0;
   out_7163621179948587032[295] = 0.0;
   out_7163621179948587032[296] = 0.0;
   out_7163621179948587032[297] = 0.0;
   out_7163621179948587032[298] = 0.0;
   out_7163621179948587032[299] = 0.0;
   out_7163621179948587032[300] = 0.0;
   out_7163621179948587032[301] = 0.0;
   out_7163621179948587032[302] = 0.0;
   out_7163621179948587032[303] = 0.0;
   out_7163621179948587032[304] = 1.0;
   out_7163621179948587032[305] = 0.0;
   out_7163621179948587032[306] = 0.0;
   out_7163621179948587032[307] = 0.0;
   out_7163621179948587032[308] = 0.0;
   out_7163621179948587032[309] = 0.0;
   out_7163621179948587032[310] = 0.0;
   out_7163621179948587032[311] = 0.0;
   out_7163621179948587032[312] = 0.0;
   out_7163621179948587032[313] = 0.0;
   out_7163621179948587032[314] = 0.0;
   out_7163621179948587032[315] = 0.0;
   out_7163621179948587032[316] = 0.0;
   out_7163621179948587032[317] = 0.0;
   out_7163621179948587032[318] = 0.0;
   out_7163621179948587032[319] = 0.0;
   out_7163621179948587032[320] = 0.0;
   out_7163621179948587032[321] = 0.0;
   out_7163621179948587032[322] = 0.0;
   out_7163621179948587032[323] = 1.0;
}
void f_fun(double *state, double dt, double *out_6126990946992233058) {
   out_6126990946992233058[0] = atan2((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), -(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]));
   out_6126990946992233058[1] = asin(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]));
   out_6126990946992233058[2] = atan2(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), -(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]));
   out_6126990946992233058[3] = dt*state[12] + state[3];
   out_6126990946992233058[4] = dt*state[13] + state[4];
   out_6126990946992233058[5] = dt*state[14] + state[5];
   out_6126990946992233058[6] = state[6];
   out_6126990946992233058[7] = state[7];
   out_6126990946992233058[8] = state[8];
   out_6126990946992233058[9] = state[9];
   out_6126990946992233058[10] = state[10];
   out_6126990946992233058[11] = state[11];
   out_6126990946992233058[12] = state[12];
   out_6126990946992233058[13] = state[13];
   out_6126990946992233058[14] = state[14];
   out_6126990946992233058[15] = state[15];
   out_6126990946992233058[16] = state[16];
   out_6126990946992233058[17] = state[17];
}
void F_fun(double *state, double dt, double *out_9051149552408621394) {
   out_9051149552408621394[0] = ((-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*cos(state[0])*cos(state[1]) - sin(state[0])*cos(dt*state[6])*cos(dt*state[7])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + ((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*cos(state[0])*cos(state[1]) - sin(dt*state[6])*sin(state[0])*cos(dt*state[7])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_9051149552408621394[1] = ((-sin(dt*state[6])*sin(dt*state[8]) - sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*cos(state[1]) - (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*sin(state[1]) - sin(state[1])*cos(dt*state[6])*cos(dt*state[7])*cos(state[0]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + (-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*sin(state[1]) + (-sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) + sin(dt*state[8])*cos(dt*state[6]))*cos(state[1]) - sin(dt*state[6])*sin(state[1])*cos(dt*state[7])*cos(state[0]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_9051149552408621394[2] = 0;
   out_9051149552408621394[3] = 0;
   out_9051149552408621394[4] = 0;
   out_9051149552408621394[5] = 0;
   out_9051149552408621394[6] = (-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(dt*cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]) + (-dt*sin(dt*state[6])*sin(dt*state[8]) - dt*sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-dt*sin(dt*state[6])*cos(dt*state[8]) + dt*sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + (-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-dt*sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]) + (-dt*sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) - dt*cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (dt*sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_9051149552408621394[7] = (-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-dt*sin(dt*state[6])*sin(dt*state[7])*cos(state[0])*cos(state[1]) + dt*sin(dt*state[6])*sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) - dt*sin(dt*state[6])*sin(state[1])*cos(dt*state[7])*cos(dt*state[8]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + (-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-dt*sin(dt*state[7])*cos(dt*state[6])*cos(state[0])*cos(state[1]) + dt*sin(dt*state[8])*sin(state[0])*cos(dt*state[6])*cos(dt*state[7])*cos(state[1]) - dt*sin(state[1])*cos(dt*state[6])*cos(dt*state[7])*cos(dt*state[8]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_9051149552408621394[8] = ((dt*sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + dt*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (dt*sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + ((dt*sin(dt*state[6])*sin(dt*state[8]) + dt*sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (-dt*sin(dt*state[6])*cos(dt*state[8]) + dt*sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_9051149552408621394[9] = 0;
   out_9051149552408621394[10] = 0;
   out_9051149552408621394[11] = 0;
   out_9051149552408621394[12] = 0;
   out_9051149552408621394[13] = 0;
   out_9051149552408621394[14] = 0;
   out_9051149552408621394[15] = 0;
   out_9051149552408621394[16] = 0;
   out_9051149552408621394[17] = 0;
   out_9051149552408621394[18] = (-sin(dt*state[7])*sin(state[0])*cos(state[1]) - sin(dt*state[8])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_9051149552408621394[19] = (-sin(dt*state[7])*sin(state[1])*cos(state[0]) + sin(dt*state[8])*sin(state[0])*sin(state[1])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_9051149552408621394[20] = 0;
   out_9051149552408621394[21] = 0;
   out_9051149552408621394[22] = 0;
   out_9051149552408621394[23] = 0;
   out_9051149552408621394[24] = 0;
   out_9051149552408621394[25] = (dt*sin(dt*state[7])*sin(dt*state[8])*sin(state[0])*cos(state[1]) - dt*sin(dt*state[7])*sin(state[1])*cos(dt*state[8]) + dt*cos(dt*state[7])*cos(state[0])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_9051149552408621394[26] = (-dt*sin(dt*state[8])*sin(state[1])*cos(dt*state[7]) - dt*sin(state[0])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_9051149552408621394[27] = 0;
   out_9051149552408621394[28] = 0;
   out_9051149552408621394[29] = 0;
   out_9051149552408621394[30] = 0;
   out_9051149552408621394[31] = 0;
   out_9051149552408621394[32] = 0;
   out_9051149552408621394[33] = 0;
   out_9051149552408621394[34] = 0;
   out_9051149552408621394[35] = 0;
   out_9051149552408621394[36] = ((sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[7]))*((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[7]))*(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_9051149552408621394[37] = (-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))*(-sin(dt*state[7])*sin(state[2])*cos(state[0])*cos(state[1]) + sin(dt*state[8])*sin(state[0])*sin(state[2])*cos(dt*state[7])*cos(state[1]) - sin(state[1])*sin(state[2])*cos(dt*state[7])*cos(dt*state[8]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))*(-sin(dt*state[7])*cos(state[0])*cos(state[1])*cos(state[2]) + sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1])*cos(state[2]) - sin(state[1])*cos(dt*state[7])*cos(dt*state[8])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_9051149552408621394[38] = ((-sin(state[0])*sin(state[2]) - sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))*(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (-sin(state[0])*sin(state[1])*sin(state[2]) - cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))*((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_9051149552408621394[39] = 0;
   out_9051149552408621394[40] = 0;
   out_9051149552408621394[41] = 0;
   out_9051149552408621394[42] = 0;
   out_9051149552408621394[43] = (-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))*(dt*(sin(state[0])*cos(state[2]) - sin(state[1])*sin(state[2])*cos(state[0]))*cos(dt*state[7]) - dt*(sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[7])*sin(dt*state[8]) - dt*sin(dt*state[7])*sin(state[2])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))*(dt*(-sin(state[0])*sin(state[2]) - sin(state[1])*cos(state[0])*cos(state[2]))*cos(dt*state[7]) - dt*(sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[7])*sin(dt*state[8]) - dt*sin(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_9051149552408621394[44] = (dt*(sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*cos(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*sin(state[2])*cos(dt*state[7])*cos(state[1]))*(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + (dt*(sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*cos(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*cos(dt*state[7])*cos(state[1])*cos(state[2]))*((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_9051149552408621394[45] = 0;
   out_9051149552408621394[46] = 0;
   out_9051149552408621394[47] = 0;
   out_9051149552408621394[48] = 0;
   out_9051149552408621394[49] = 0;
   out_9051149552408621394[50] = 0;
   out_9051149552408621394[51] = 0;
   out_9051149552408621394[52] = 0;
   out_9051149552408621394[53] = 0;
   out_9051149552408621394[54] = 0;
   out_9051149552408621394[55] = 0;
   out_9051149552408621394[56] = 0;
   out_9051149552408621394[57] = 1;
   out_9051149552408621394[58] = 0;
   out_9051149552408621394[59] = 0;
   out_9051149552408621394[60] = 0;
   out_9051149552408621394[61] = 0;
   out_9051149552408621394[62] = 0;
   out_9051149552408621394[63] = 0;
   out_9051149552408621394[64] = 0;
   out_9051149552408621394[65] = 0;
   out_9051149552408621394[66] = dt;
   out_9051149552408621394[67] = 0;
   out_9051149552408621394[68] = 0;
   out_9051149552408621394[69] = 0;
   out_9051149552408621394[70] = 0;
   out_9051149552408621394[71] = 0;
   out_9051149552408621394[72] = 0;
   out_9051149552408621394[73] = 0;
   out_9051149552408621394[74] = 0;
   out_9051149552408621394[75] = 0;
   out_9051149552408621394[76] = 1;
   out_9051149552408621394[77] = 0;
   out_9051149552408621394[78] = 0;
   out_9051149552408621394[79] = 0;
   out_9051149552408621394[80] = 0;
   out_9051149552408621394[81] = 0;
   out_9051149552408621394[82] = 0;
   out_9051149552408621394[83] = 0;
   out_9051149552408621394[84] = 0;
   out_9051149552408621394[85] = dt;
   out_9051149552408621394[86] = 0;
   out_9051149552408621394[87] = 0;
   out_9051149552408621394[88] = 0;
   out_9051149552408621394[89] = 0;
   out_9051149552408621394[90] = 0;
   out_9051149552408621394[91] = 0;
   out_9051149552408621394[92] = 0;
   out_9051149552408621394[93] = 0;
   out_9051149552408621394[94] = 0;
   out_9051149552408621394[95] = 1;
   out_9051149552408621394[96] = 0;
   out_9051149552408621394[97] = 0;
   out_9051149552408621394[98] = 0;
   out_9051149552408621394[99] = 0;
   out_9051149552408621394[100] = 0;
   out_9051149552408621394[101] = 0;
   out_9051149552408621394[102] = 0;
   out_9051149552408621394[103] = 0;
   out_9051149552408621394[104] = dt;
   out_9051149552408621394[105] = 0;
   out_9051149552408621394[106] = 0;
   out_9051149552408621394[107] = 0;
   out_9051149552408621394[108] = 0;
   out_9051149552408621394[109] = 0;
   out_9051149552408621394[110] = 0;
   out_9051149552408621394[111] = 0;
   out_9051149552408621394[112] = 0;
   out_9051149552408621394[113] = 0;
   out_9051149552408621394[114] = 1;
   out_9051149552408621394[115] = 0;
   out_9051149552408621394[116] = 0;
   out_9051149552408621394[117] = 0;
   out_9051149552408621394[118] = 0;
   out_9051149552408621394[119] = 0;
   out_9051149552408621394[120] = 0;
   out_9051149552408621394[121] = 0;
   out_9051149552408621394[122] = 0;
   out_9051149552408621394[123] = 0;
   out_9051149552408621394[124] = 0;
   out_9051149552408621394[125] = 0;
   out_9051149552408621394[126] = 0;
   out_9051149552408621394[127] = 0;
   out_9051149552408621394[128] = 0;
   out_9051149552408621394[129] = 0;
   out_9051149552408621394[130] = 0;
   out_9051149552408621394[131] = 0;
   out_9051149552408621394[132] = 0;
   out_9051149552408621394[133] = 1;
   out_9051149552408621394[134] = 0;
   out_9051149552408621394[135] = 0;
   out_9051149552408621394[136] = 0;
   out_9051149552408621394[137] = 0;
   out_9051149552408621394[138] = 0;
   out_9051149552408621394[139] = 0;
   out_9051149552408621394[140] = 0;
   out_9051149552408621394[141] = 0;
   out_9051149552408621394[142] = 0;
   out_9051149552408621394[143] = 0;
   out_9051149552408621394[144] = 0;
   out_9051149552408621394[145] = 0;
   out_9051149552408621394[146] = 0;
   out_9051149552408621394[147] = 0;
   out_9051149552408621394[148] = 0;
   out_9051149552408621394[149] = 0;
   out_9051149552408621394[150] = 0;
   out_9051149552408621394[151] = 0;
   out_9051149552408621394[152] = 1;
   out_9051149552408621394[153] = 0;
   out_9051149552408621394[154] = 0;
   out_9051149552408621394[155] = 0;
   out_9051149552408621394[156] = 0;
   out_9051149552408621394[157] = 0;
   out_9051149552408621394[158] = 0;
   out_9051149552408621394[159] = 0;
   out_9051149552408621394[160] = 0;
   out_9051149552408621394[161] = 0;
   out_9051149552408621394[162] = 0;
   out_9051149552408621394[163] = 0;
   out_9051149552408621394[164] = 0;
   out_9051149552408621394[165] = 0;
   out_9051149552408621394[166] = 0;
   out_9051149552408621394[167] = 0;
   out_9051149552408621394[168] = 0;
   out_9051149552408621394[169] = 0;
   out_9051149552408621394[170] = 0;
   out_9051149552408621394[171] = 1;
   out_9051149552408621394[172] = 0;
   out_9051149552408621394[173] = 0;
   out_9051149552408621394[174] = 0;
   out_9051149552408621394[175] = 0;
   out_9051149552408621394[176] = 0;
   out_9051149552408621394[177] = 0;
   out_9051149552408621394[178] = 0;
   out_9051149552408621394[179] = 0;
   out_9051149552408621394[180] = 0;
   out_9051149552408621394[181] = 0;
   out_9051149552408621394[182] = 0;
   out_9051149552408621394[183] = 0;
   out_9051149552408621394[184] = 0;
   out_9051149552408621394[185] = 0;
   out_9051149552408621394[186] = 0;
   out_9051149552408621394[187] = 0;
   out_9051149552408621394[188] = 0;
   out_9051149552408621394[189] = 0;
   out_9051149552408621394[190] = 1;
   out_9051149552408621394[191] = 0;
   out_9051149552408621394[192] = 0;
   out_9051149552408621394[193] = 0;
   out_9051149552408621394[194] = 0;
   out_9051149552408621394[195] = 0;
   out_9051149552408621394[196] = 0;
   out_9051149552408621394[197] = 0;
   out_9051149552408621394[198] = 0;
   out_9051149552408621394[199] = 0;
   out_9051149552408621394[200] = 0;
   out_9051149552408621394[201] = 0;
   out_9051149552408621394[202] = 0;
   out_9051149552408621394[203] = 0;
   out_9051149552408621394[204] = 0;
   out_9051149552408621394[205] = 0;
   out_9051149552408621394[206] = 0;
   out_9051149552408621394[207] = 0;
   out_9051149552408621394[208] = 0;
   out_9051149552408621394[209] = 1;
   out_9051149552408621394[210] = 0;
   out_9051149552408621394[211] = 0;
   out_9051149552408621394[212] = 0;
   out_9051149552408621394[213] = 0;
   out_9051149552408621394[214] = 0;
   out_9051149552408621394[215] = 0;
   out_9051149552408621394[216] = 0;
   out_9051149552408621394[217] = 0;
   out_9051149552408621394[218] = 0;
   out_9051149552408621394[219] = 0;
   out_9051149552408621394[220] = 0;
   out_9051149552408621394[221] = 0;
   out_9051149552408621394[222] = 0;
   out_9051149552408621394[223] = 0;
   out_9051149552408621394[224] = 0;
   out_9051149552408621394[225] = 0;
   out_9051149552408621394[226] = 0;
   out_9051149552408621394[227] = 0;
   out_9051149552408621394[228] = 1;
   out_9051149552408621394[229] = 0;
   out_9051149552408621394[230] = 0;
   out_9051149552408621394[231] = 0;
   out_9051149552408621394[232] = 0;
   out_9051149552408621394[233] = 0;
   out_9051149552408621394[234] = 0;
   out_9051149552408621394[235] = 0;
   out_9051149552408621394[236] = 0;
   out_9051149552408621394[237] = 0;
   out_9051149552408621394[238] = 0;
   out_9051149552408621394[239] = 0;
   out_9051149552408621394[240] = 0;
   out_9051149552408621394[241] = 0;
   out_9051149552408621394[242] = 0;
   out_9051149552408621394[243] = 0;
   out_9051149552408621394[244] = 0;
   out_9051149552408621394[245] = 0;
   out_9051149552408621394[246] = 0;
   out_9051149552408621394[247] = 1;
   out_9051149552408621394[248] = 0;
   out_9051149552408621394[249] = 0;
   out_9051149552408621394[250] = 0;
   out_9051149552408621394[251] = 0;
   out_9051149552408621394[252] = 0;
   out_9051149552408621394[253] = 0;
   out_9051149552408621394[254] = 0;
   out_9051149552408621394[255] = 0;
   out_9051149552408621394[256] = 0;
   out_9051149552408621394[257] = 0;
   out_9051149552408621394[258] = 0;
   out_9051149552408621394[259] = 0;
   out_9051149552408621394[260] = 0;
   out_9051149552408621394[261] = 0;
   out_9051149552408621394[262] = 0;
   out_9051149552408621394[263] = 0;
   out_9051149552408621394[264] = 0;
   out_9051149552408621394[265] = 0;
   out_9051149552408621394[266] = 1;
   out_9051149552408621394[267] = 0;
   out_9051149552408621394[268] = 0;
   out_9051149552408621394[269] = 0;
   out_9051149552408621394[270] = 0;
   out_9051149552408621394[271] = 0;
   out_9051149552408621394[272] = 0;
   out_9051149552408621394[273] = 0;
   out_9051149552408621394[274] = 0;
   out_9051149552408621394[275] = 0;
   out_9051149552408621394[276] = 0;
   out_9051149552408621394[277] = 0;
   out_9051149552408621394[278] = 0;
   out_9051149552408621394[279] = 0;
   out_9051149552408621394[280] = 0;
   out_9051149552408621394[281] = 0;
   out_9051149552408621394[282] = 0;
   out_9051149552408621394[283] = 0;
   out_9051149552408621394[284] = 0;
   out_9051149552408621394[285] = 1;
   out_9051149552408621394[286] = 0;
   out_9051149552408621394[287] = 0;
   out_9051149552408621394[288] = 0;
   out_9051149552408621394[289] = 0;
   out_9051149552408621394[290] = 0;
   out_9051149552408621394[291] = 0;
   out_9051149552408621394[292] = 0;
   out_9051149552408621394[293] = 0;
   out_9051149552408621394[294] = 0;
   out_9051149552408621394[295] = 0;
   out_9051149552408621394[296] = 0;
   out_9051149552408621394[297] = 0;
   out_9051149552408621394[298] = 0;
   out_9051149552408621394[299] = 0;
   out_9051149552408621394[300] = 0;
   out_9051149552408621394[301] = 0;
   out_9051149552408621394[302] = 0;
   out_9051149552408621394[303] = 0;
   out_9051149552408621394[304] = 1;
   out_9051149552408621394[305] = 0;
   out_9051149552408621394[306] = 0;
   out_9051149552408621394[307] = 0;
   out_9051149552408621394[308] = 0;
   out_9051149552408621394[309] = 0;
   out_9051149552408621394[310] = 0;
   out_9051149552408621394[311] = 0;
   out_9051149552408621394[312] = 0;
   out_9051149552408621394[313] = 0;
   out_9051149552408621394[314] = 0;
   out_9051149552408621394[315] = 0;
   out_9051149552408621394[316] = 0;
   out_9051149552408621394[317] = 0;
   out_9051149552408621394[318] = 0;
   out_9051149552408621394[319] = 0;
   out_9051149552408621394[320] = 0;
   out_9051149552408621394[321] = 0;
   out_9051149552408621394[322] = 0;
   out_9051149552408621394[323] = 1;
}
void h_4(double *state, double *unused, double *out_2841665720625775371) {
   out_2841665720625775371[0] = state[6] + state[9];
   out_2841665720625775371[1] = state[7] + state[10];
   out_2841665720625775371[2] = state[8] + state[11];
}
void H_4(double *state, double *unused, double *out_1780740486109234310) {
   out_1780740486109234310[0] = 0;
   out_1780740486109234310[1] = 0;
   out_1780740486109234310[2] = 0;
   out_1780740486109234310[3] = 0;
   out_1780740486109234310[4] = 0;
   out_1780740486109234310[5] = 0;
   out_1780740486109234310[6] = 1;
   out_1780740486109234310[7] = 0;
   out_1780740486109234310[8] = 0;
   out_1780740486109234310[9] = 1;
   out_1780740486109234310[10] = 0;
   out_1780740486109234310[11] = 0;
   out_1780740486109234310[12] = 0;
   out_1780740486109234310[13] = 0;
   out_1780740486109234310[14] = 0;
   out_1780740486109234310[15] = 0;
   out_1780740486109234310[16] = 0;
   out_1780740486109234310[17] = 0;
   out_1780740486109234310[18] = 0;
   out_1780740486109234310[19] = 0;
   out_1780740486109234310[20] = 0;
   out_1780740486109234310[21] = 0;
   out_1780740486109234310[22] = 0;
   out_1780740486109234310[23] = 0;
   out_1780740486109234310[24] = 0;
   out_1780740486109234310[25] = 1;
   out_1780740486109234310[26] = 0;
   out_1780740486109234310[27] = 0;
   out_1780740486109234310[28] = 1;
   out_1780740486109234310[29] = 0;
   out_1780740486109234310[30] = 0;
   out_1780740486109234310[31] = 0;
   out_1780740486109234310[32] = 0;
   out_1780740486109234310[33] = 0;
   out_1780740486109234310[34] = 0;
   out_1780740486109234310[35] = 0;
   out_1780740486109234310[36] = 0;
   out_1780740486109234310[37] = 0;
   out_1780740486109234310[38] = 0;
   out_1780740486109234310[39] = 0;
   out_1780740486109234310[40] = 0;
   out_1780740486109234310[41] = 0;
   out_1780740486109234310[42] = 0;
   out_1780740486109234310[43] = 0;
   out_1780740486109234310[44] = 1;
   out_1780740486109234310[45] = 0;
   out_1780740486109234310[46] = 0;
   out_1780740486109234310[47] = 1;
   out_1780740486109234310[48] = 0;
   out_1780740486109234310[49] = 0;
   out_1780740486109234310[50] = 0;
   out_1780740486109234310[51] = 0;
   out_1780740486109234310[52] = 0;
   out_1780740486109234310[53] = 0;
}
void h_10(double *state, double *unused, double *out_3096530836029618195) {
   out_3096530836029618195[0] = 9.8100000000000005*sin(state[1]) - state[4]*state[8] + state[5]*state[7] + state[12] + state[15];
   out_3096530836029618195[1] = -9.8100000000000005*sin(state[0])*cos(state[1]) + state[3]*state[8] - state[5]*state[6] + state[13] + state[16];
   out_3096530836029618195[2] = -9.8100000000000005*cos(state[0])*cos(state[1]) - state[3]*state[7] + state[4]*state[6] + state[14] + state[17];
}
void H_10(double *state, double *unused, double *out_648291139148111879) {
   out_648291139148111879[0] = 0;
   out_648291139148111879[1] = 9.8100000000000005*cos(state[1]);
   out_648291139148111879[2] = 0;
   out_648291139148111879[3] = 0;
   out_648291139148111879[4] = -state[8];
   out_648291139148111879[5] = state[7];
   out_648291139148111879[6] = 0;
   out_648291139148111879[7] = state[5];
   out_648291139148111879[8] = -state[4];
   out_648291139148111879[9] = 0;
   out_648291139148111879[10] = 0;
   out_648291139148111879[11] = 0;
   out_648291139148111879[12] = 1;
   out_648291139148111879[13] = 0;
   out_648291139148111879[14] = 0;
   out_648291139148111879[15] = 1;
   out_648291139148111879[16] = 0;
   out_648291139148111879[17] = 0;
   out_648291139148111879[18] = -9.8100000000000005*cos(state[0])*cos(state[1]);
   out_648291139148111879[19] = 9.8100000000000005*sin(state[0])*sin(state[1]);
   out_648291139148111879[20] = 0;
   out_648291139148111879[21] = state[8];
   out_648291139148111879[22] = 0;
   out_648291139148111879[23] = -state[6];
   out_648291139148111879[24] = -state[5];
   out_648291139148111879[25] = 0;
   out_648291139148111879[26] = state[3];
   out_648291139148111879[27] = 0;
   out_648291139148111879[28] = 0;
   out_648291139148111879[29] = 0;
   out_648291139148111879[30] = 0;
   out_648291139148111879[31] = 1;
   out_648291139148111879[32] = 0;
   out_648291139148111879[33] = 0;
   out_648291139148111879[34] = 1;
   out_648291139148111879[35] = 0;
   out_648291139148111879[36] = 9.8100000000000005*sin(state[0])*cos(state[1]);
   out_648291139148111879[37] = 9.8100000000000005*sin(state[1])*cos(state[0]);
   out_648291139148111879[38] = 0;
   out_648291139148111879[39] = -state[7];
   out_648291139148111879[40] = state[6];
   out_648291139148111879[41] = 0;
   out_648291139148111879[42] = state[4];
   out_648291139148111879[43] = -state[3];
   out_648291139148111879[44] = 0;
   out_648291139148111879[45] = 0;
   out_648291139148111879[46] = 0;
   out_648291139148111879[47] = 0;
   out_648291139148111879[48] = 0;
   out_648291139148111879[49] = 0;
   out_648291139148111879[50] = 1;
   out_648291139148111879[51] = 0;
   out_648291139148111879[52] = 0;
   out_648291139148111879[53] = 1;
}
void h_13(double *state, double *unused, double *out_779956585054119351) {
   out_779956585054119351[0] = state[3];
   out_779956585054119351[1] = state[4];
   out_779956585054119351[2] = state[5];
}
void H_13(double *state, double *unused, double *out_1431533339223098491) {
   out_1431533339223098491[0] = 0;
   out_1431533339223098491[1] = 0;
   out_1431533339223098491[2] = 0;
   out_1431533339223098491[3] = 1;
   out_1431533339223098491[4] = 0;
   out_1431533339223098491[5] = 0;
   out_1431533339223098491[6] = 0;
   out_1431533339223098491[7] = 0;
   out_1431533339223098491[8] = 0;
   out_1431533339223098491[9] = 0;
   out_1431533339223098491[10] = 0;
   out_1431533339223098491[11] = 0;
   out_1431533339223098491[12] = 0;
   out_1431533339223098491[13] = 0;
   out_1431533339223098491[14] = 0;
   out_1431533339223098491[15] = 0;
   out_1431533339223098491[16] = 0;
   out_1431533339223098491[17] = 0;
   out_1431533339223098491[18] = 0;
   out_1431533339223098491[19] = 0;
   out_1431533339223098491[20] = 0;
   out_1431533339223098491[21] = 0;
   out_1431533339223098491[22] = 1;
   out_1431533339223098491[23] = 0;
   out_1431533339223098491[24] = 0;
   out_1431533339223098491[25] = 0;
   out_1431533339223098491[26] = 0;
   out_1431533339223098491[27] = 0;
   out_1431533339223098491[28] = 0;
   out_1431533339223098491[29] = 0;
   out_1431533339223098491[30] = 0;
   out_1431533339223098491[31] = 0;
   out_1431533339223098491[32] = 0;
   out_1431533339223098491[33] = 0;
   out_1431533339223098491[34] = 0;
   out_1431533339223098491[35] = 0;
   out_1431533339223098491[36] = 0;
   out_1431533339223098491[37] = 0;
   out_1431533339223098491[38] = 0;
   out_1431533339223098491[39] = 0;
   out_1431533339223098491[40] = 0;
   out_1431533339223098491[41] = 1;
   out_1431533339223098491[42] = 0;
   out_1431533339223098491[43] = 0;
   out_1431533339223098491[44] = 0;
   out_1431533339223098491[45] = 0;
   out_1431533339223098491[46] = 0;
   out_1431533339223098491[47] = 0;
   out_1431533339223098491[48] = 0;
   out_1431533339223098491[49] = 0;
   out_1431533339223098491[50] = 0;
   out_1431533339223098491[51] = 0;
   out_1431533339223098491[52] = 0;
   out_1431533339223098491[53] = 0;
}
void h_14(double *state, double *unused, double *out_6151109285728117623) {
   out_6151109285728117623[0] = state[6];
   out_6151109285728117623[1] = state[7];
   out_6151109285728117623[2] = state[8];
}
void H_14(double *state, double *unused, double *out_2182500370230250219) {
   out_2182500370230250219[0] = 0;
   out_2182500370230250219[1] = 0;
   out_2182500370230250219[2] = 0;
   out_2182500370230250219[3] = 0;
   out_2182500370230250219[4] = 0;
   out_2182500370230250219[5] = 0;
   out_2182500370230250219[6] = 1;
   out_2182500370230250219[7] = 0;
   out_2182500370230250219[8] = 0;
   out_2182500370230250219[9] = 0;
   out_2182500370230250219[10] = 0;
   out_2182500370230250219[11] = 0;
   out_2182500370230250219[12] = 0;
   out_2182500370230250219[13] = 0;
   out_2182500370230250219[14] = 0;
   out_2182500370230250219[15] = 0;
   out_2182500370230250219[16] = 0;
   out_2182500370230250219[17] = 0;
   out_2182500370230250219[18] = 0;
   out_2182500370230250219[19] = 0;
   out_2182500370230250219[20] = 0;
   out_2182500370230250219[21] = 0;
   out_2182500370230250219[22] = 0;
   out_2182500370230250219[23] = 0;
   out_2182500370230250219[24] = 0;
   out_2182500370230250219[25] = 1;
   out_2182500370230250219[26] = 0;
   out_2182500370230250219[27] = 0;
   out_2182500370230250219[28] = 0;
   out_2182500370230250219[29] = 0;
   out_2182500370230250219[30] = 0;
   out_2182500370230250219[31] = 0;
   out_2182500370230250219[32] = 0;
   out_2182500370230250219[33] = 0;
   out_2182500370230250219[34] = 0;
   out_2182500370230250219[35] = 0;
   out_2182500370230250219[36] = 0;
   out_2182500370230250219[37] = 0;
   out_2182500370230250219[38] = 0;
   out_2182500370230250219[39] = 0;
   out_2182500370230250219[40] = 0;
   out_2182500370230250219[41] = 0;
   out_2182500370230250219[42] = 0;
   out_2182500370230250219[43] = 0;
   out_2182500370230250219[44] = 1;
   out_2182500370230250219[45] = 0;
   out_2182500370230250219[46] = 0;
   out_2182500370230250219[47] = 0;
   out_2182500370230250219[48] = 0;
   out_2182500370230250219[49] = 0;
   out_2182500370230250219[50] = 0;
   out_2182500370230250219[51] = 0;
   out_2182500370230250219[52] = 0;
   out_2182500370230250219[53] = 0;
}
#include <eigen3/Eigen/Dense>
#include <iostream>

typedef Eigen::Matrix<double, DIM, DIM, Eigen::RowMajor> DDM;
typedef Eigen::Matrix<double, EDIM, EDIM, Eigen::RowMajor> EEM;
typedef Eigen::Matrix<double, DIM, EDIM, Eigen::RowMajor> DEM;

void predict(double *in_x, double *in_P, double *in_Q, double dt) {
  typedef Eigen::Matrix<double, MEDIM, MEDIM, Eigen::RowMajor> RRM;

  double nx[DIM] = {0};
  double in_F[EDIM*EDIM] = {0};

  // functions from sympy
  f_fun(in_x, dt, nx);
  F_fun(in_x, dt, in_F);


  EEM F(in_F);
  EEM P(in_P);
  EEM Q(in_Q);

  RRM F_main = F.topLeftCorner(MEDIM, MEDIM);
  P.topLeftCorner(MEDIM, MEDIM) = (F_main * P.topLeftCorner(MEDIM, MEDIM)) * F_main.transpose();
  P.topRightCorner(MEDIM, EDIM - MEDIM) = F_main * P.topRightCorner(MEDIM, EDIM - MEDIM);
  P.bottomLeftCorner(EDIM - MEDIM, MEDIM) = P.bottomLeftCorner(EDIM - MEDIM, MEDIM) * F_main.transpose();

  P = P + dt*Q;

  // copy out state
  memcpy(in_x, nx, DIM * sizeof(double));
  memcpy(in_P, P.data(), EDIM * EDIM * sizeof(double));
}

// note: extra_args dim only correct when null space projecting
// otherwise 1
template <int ZDIM, int EADIM, bool MAHA_TEST>
void update(double *in_x, double *in_P, Hfun h_fun, Hfun H_fun, Hfun Hea_fun, double *in_z, double *in_R, double *in_ea, double MAHA_THRESHOLD) {
  typedef Eigen::Matrix<double, ZDIM, ZDIM, Eigen::RowMajor> ZZM;
  typedef Eigen::Matrix<double, ZDIM, DIM, Eigen::RowMajor> ZDM;
  typedef Eigen::Matrix<double, Eigen::Dynamic, EDIM, Eigen::RowMajor> XEM;
  //typedef Eigen::Matrix<double, EDIM, ZDIM, Eigen::RowMajor> EZM;
  typedef Eigen::Matrix<double, Eigen::Dynamic, 1> X1M;
  typedef Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor> XXM;

  double in_hx[ZDIM] = {0};
  double in_H[ZDIM * DIM] = {0};
  double in_H_mod[EDIM * DIM] = {0};
  double delta_x[EDIM] = {0};
  double x_new[DIM] = {0};


  // state x, P
  Eigen::Matrix<double, ZDIM, 1> z(in_z);
  EEM P(in_P);
  ZZM pre_R(in_R);

  // functions from sympy
  h_fun(in_x, in_ea, in_hx);
  H_fun(in_x, in_ea, in_H);
  ZDM pre_H(in_H);

  // get y (y = z - hx)
  Eigen::Matrix<double, ZDIM, 1> pre_y(in_hx); pre_y = z - pre_y;
  X1M y; XXM H; XXM R;
  if (Hea_fun){
    typedef Eigen::Matrix<double, ZDIM, EADIM, Eigen::RowMajor> ZAM;
    double in_Hea[ZDIM * EADIM] = {0};
    Hea_fun(in_x, in_ea, in_Hea);
    ZAM Hea(in_Hea);
    XXM A = Hea.transpose().fullPivLu().kernel();


    y = A.transpose() * pre_y;
    H = A.transpose() * pre_H;
    R = A.transpose() * pre_R * A;
  } else {
    y = pre_y;
    H = pre_H;
    R = pre_R;
  }
  // get modified H
  H_mod_fun(in_x, in_H_mod);
  DEM H_mod(in_H_mod);
  XEM H_err = H * H_mod;

  // Do mahalobis distance test
  if (MAHA_TEST){
    XXM a = (H_err * P * H_err.transpose() + R).inverse();
    double maha_dist = y.transpose() * a * y;
    if (maha_dist > MAHA_THRESHOLD){
      R = 1.0e16 * R;
    }
  }

  // Outlier resilient weighting
  double weight = 1;//(1.5)/(1 + y.squaredNorm()/R.sum());

  // kalman gains and I_KH
  XXM S = ((H_err * P) * H_err.transpose()) + R/weight;
  XEM KT = S.fullPivLu().solve(H_err * P.transpose());
  //EZM K = KT.transpose(); TODO: WHY DOES THIS NOT COMPILE?
  //EZM K = S.fullPivLu().solve(H_err * P.transpose()).transpose();
  //std::cout << "Here is the matrix rot:\n" << K << std::endl;
  EEM I_KH = Eigen::Matrix<double, EDIM, EDIM>::Identity() - (KT.transpose() * H_err);

  // update state by injecting dx
  Eigen::Matrix<double, EDIM, 1> dx(delta_x);
  dx  = (KT.transpose() * y);
  memcpy(delta_x, dx.data(), EDIM * sizeof(double));
  err_fun(in_x, delta_x, x_new);
  Eigen::Matrix<double, DIM, 1> x(x_new);

  // update cov
  P = ((I_KH * P) * I_KH.transpose()) + ((KT.transpose() * R) * KT);

  // copy out state
  memcpy(in_x, x.data(), DIM * sizeof(double));
  memcpy(in_P, P.data(), EDIM * EDIM * sizeof(double));
  memcpy(in_z, y.data(), y.rows() * sizeof(double));
}




}
extern "C" {

void pose_update_4(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_4, H_4, NULL, in_z, in_R, in_ea, MAHA_THRESH_4);
}
void pose_update_10(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_10, H_10, NULL, in_z, in_R, in_ea, MAHA_THRESH_10);
}
void pose_update_13(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_13, H_13, NULL, in_z, in_R, in_ea, MAHA_THRESH_13);
}
void pose_update_14(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_14, H_14, NULL, in_z, in_R, in_ea, MAHA_THRESH_14);
}
void pose_err_fun(double *nom_x, double *delta_x, double *out_7703134017512807477) {
  err_fun(nom_x, delta_x, out_7703134017512807477);
}
void pose_inv_err_fun(double *nom_x, double *true_x, double *out_3475276611722761554) {
  inv_err_fun(nom_x, true_x, out_3475276611722761554);
}
void pose_H_mod_fun(double *state, double *out_7163621179948587032) {
  H_mod_fun(state, out_7163621179948587032);
}
void pose_f_fun(double *state, double dt, double *out_6126990946992233058) {
  f_fun(state,  dt, out_6126990946992233058);
}
void pose_F_fun(double *state, double dt, double *out_9051149552408621394) {
  F_fun(state,  dt, out_9051149552408621394);
}
void pose_h_4(double *state, double *unused, double *out_2841665720625775371) {
  h_4(state, unused, out_2841665720625775371);
}
void pose_H_4(double *state, double *unused, double *out_1780740486109234310) {
  H_4(state, unused, out_1780740486109234310);
}
void pose_h_10(double *state, double *unused, double *out_3096530836029618195) {
  h_10(state, unused, out_3096530836029618195);
}
void pose_H_10(double *state, double *unused, double *out_648291139148111879) {
  H_10(state, unused, out_648291139148111879);
}
void pose_h_13(double *state, double *unused, double *out_779956585054119351) {
  h_13(state, unused, out_779956585054119351);
}
void pose_H_13(double *state, double *unused, double *out_1431533339223098491) {
  H_13(state, unused, out_1431533339223098491);
}
void pose_h_14(double *state, double *unused, double *out_6151109285728117623) {
  h_14(state, unused, out_6151109285728117623);
}
void pose_H_14(double *state, double *unused, double *out_2182500370230250219) {
  H_14(state, unused, out_2182500370230250219);
}
void pose_predict(double *in_x, double *in_P, double *in_Q, double dt) {
  predict(in_x, in_P, in_Q, dt);
}
}

const EKF pose = {
  .name = "pose",
  .kinds = { 4, 10, 13, 14 },
  .feature_kinds = {  },
  .f_fun = pose_f_fun,
  .F_fun = pose_F_fun,
  .err_fun = pose_err_fun,
  .inv_err_fun = pose_inv_err_fun,
  .H_mod_fun = pose_H_mod_fun,
  .predict = pose_predict,
  .hs = {
    { 4, pose_h_4 },
    { 10, pose_h_10 },
    { 13, pose_h_13 },
    { 14, pose_h_14 },
  },
  .Hs = {
    { 4, pose_H_4 },
    { 10, pose_H_10 },
    { 13, pose_H_13 },
    { 14, pose_H_14 },
  },
  .updates = {
    { 4, pose_update_4 },
    { 10, pose_update_10 },
    { 13, pose_update_13 },
    { 14, pose_update_14 },
  },
  .Hes = {
  },
  .sets = {
  },
  .extra_routines = {
  },
};

ekf_lib_init(pose)
