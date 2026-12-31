#include "car.h"

namespace {
#define DIM 9
#define EDIM 9
#define MEDIM 9
typedef void (*Hfun)(double *, double *, double *);

double rotational_inertia;

void set_rotational_inertia(double x){ rotational_inertia = x;}

double center_to_front;

void set_center_to_front(double x){ center_to_front = x;}

double center_to_rear;

void set_center_to_rear(double x){ center_to_rear = x;}

double stiffness_front;

void set_stiffness_front(double x){ stiffness_front = x;}

double stiffness_rear;

void set_stiffness_rear(double x){ stiffness_rear = x;}
const static double MAHA_THRESH_25 = 3.8414588206941227;
const static double MAHA_THRESH_24 = 5.991464547107981;
const static double MAHA_THRESH_30 = 3.8414588206941227;
const static double MAHA_THRESH_26 = 3.8414588206941227;
const static double MAHA_THRESH_27 = 3.8414588206941227;
const static double MAHA_THRESH_29 = 3.8414588206941227;
const static double MAHA_THRESH_28 = 3.8414588206941227;
const static double MAHA_THRESH_31 = 3.8414588206941227;

/******************************************************************************
 *                      Code generated with SymPy 1.14.0                      *
 *                                                                            *
 *              See http://www.sympy.org/ for more information.               *
 *                                                                            *
 *                         This file is part of 'ekf'                         *
 ******************************************************************************/
void err_fun(double *nom_x, double *delta_x, double *out_1093985908857883360) {
   out_1093985908857883360[0] = delta_x[0] + nom_x[0];
   out_1093985908857883360[1] = delta_x[1] + nom_x[1];
   out_1093985908857883360[2] = delta_x[2] + nom_x[2];
   out_1093985908857883360[3] = delta_x[3] + nom_x[3];
   out_1093985908857883360[4] = delta_x[4] + nom_x[4];
   out_1093985908857883360[5] = delta_x[5] + nom_x[5];
   out_1093985908857883360[6] = delta_x[6] + nom_x[6];
   out_1093985908857883360[7] = delta_x[7] + nom_x[7];
   out_1093985908857883360[8] = delta_x[8] + nom_x[8];
}
void inv_err_fun(double *nom_x, double *true_x, double *out_5717689682586569017) {
   out_5717689682586569017[0] = -nom_x[0] + true_x[0];
   out_5717689682586569017[1] = -nom_x[1] + true_x[1];
   out_5717689682586569017[2] = -nom_x[2] + true_x[2];
   out_5717689682586569017[3] = -nom_x[3] + true_x[3];
   out_5717689682586569017[4] = -nom_x[4] + true_x[4];
   out_5717689682586569017[5] = -nom_x[5] + true_x[5];
   out_5717689682586569017[6] = -nom_x[6] + true_x[6];
   out_5717689682586569017[7] = -nom_x[7] + true_x[7];
   out_5717689682586569017[8] = -nom_x[8] + true_x[8];
}
void H_mod_fun(double *state, double *out_4360040473510525582) {
   out_4360040473510525582[0] = 1.0;
   out_4360040473510525582[1] = 0.0;
   out_4360040473510525582[2] = 0.0;
   out_4360040473510525582[3] = 0.0;
   out_4360040473510525582[4] = 0.0;
   out_4360040473510525582[5] = 0.0;
   out_4360040473510525582[6] = 0.0;
   out_4360040473510525582[7] = 0.0;
   out_4360040473510525582[8] = 0.0;
   out_4360040473510525582[9] = 0.0;
   out_4360040473510525582[10] = 1.0;
   out_4360040473510525582[11] = 0.0;
   out_4360040473510525582[12] = 0.0;
   out_4360040473510525582[13] = 0.0;
   out_4360040473510525582[14] = 0.0;
   out_4360040473510525582[15] = 0.0;
   out_4360040473510525582[16] = 0.0;
   out_4360040473510525582[17] = 0.0;
   out_4360040473510525582[18] = 0.0;
   out_4360040473510525582[19] = 0.0;
   out_4360040473510525582[20] = 1.0;
   out_4360040473510525582[21] = 0.0;
   out_4360040473510525582[22] = 0.0;
   out_4360040473510525582[23] = 0.0;
   out_4360040473510525582[24] = 0.0;
   out_4360040473510525582[25] = 0.0;
   out_4360040473510525582[26] = 0.0;
   out_4360040473510525582[27] = 0.0;
   out_4360040473510525582[28] = 0.0;
   out_4360040473510525582[29] = 0.0;
   out_4360040473510525582[30] = 1.0;
   out_4360040473510525582[31] = 0.0;
   out_4360040473510525582[32] = 0.0;
   out_4360040473510525582[33] = 0.0;
   out_4360040473510525582[34] = 0.0;
   out_4360040473510525582[35] = 0.0;
   out_4360040473510525582[36] = 0.0;
   out_4360040473510525582[37] = 0.0;
   out_4360040473510525582[38] = 0.0;
   out_4360040473510525582[39] = 0.0;
   out_4360040473510525582[40] = 1.0;
   out_4360040473510525582[41] = 0.0;
   out_4360040473510525582[42] = 0.0;
   out_4360040473510525582[43] = 0.0;
   out_4360040473510525582[44] = 0.0;
   out_4360040473510525582[45] = 0.0;
   out_4360040473510525582[46] = 0.0;
   out_4360040473510525582[47] = 0.0;
   out_4360040473510525582[48] = 0.0;
   out_4360040473510525582[49] = 0.0;
   out_4360040473510525582[50] = 1.0;
   out_4360040473510525582[51] = 0.0;
   out_4360040473510525582[52] = 0.0;
   out_4360040473510525582[53] = 0.0;
   out_4360040473510525582[54] = 0.0;
   out_4360040473510525582[55] = 0.0;
   out_4360040473510525582[56] = 0.0;
   out_4360040473510525582[57] = 0.0;
   out_4360040473510525582[58] = 0.0;
   out_4360040473510525582[59] = 0.0;
   out_4360040473510525582[60] = 1.0;
   out_4360040473510525582[61] = 0.0;
   out_4360040473510525582[62] = 0.0;
   out_4360040473510525582[63] = 0.0;
   out_4360040473510525582[64] = 0.0;
   out_4360040473510525582[65] = 0.0;
   out_4360040473510525582[66] = 0.0;
   out_4360040473510525582[67] = 0.0;
   out_4360040473510525582[68] = 0.0;
   out_4360040473510525582[69] = 0.0;
   out_4360040473510525582[70] = 1.0;
   out_4360040473510525582[71] = 0.0;
   out_4360040473510525582[72] = 0.0;
   out_4360040473510525582[73] = 0.0;
   out_4360040473510525582[74] = 0.0;
   out_4360040473510525582[75] = 0.0;
   out_4360040473510525582[76] = 0.0;
   out_4360040473510525582[77] = 0.0;
   out_4360040473510525582[78] = 0.0;
   out_4360040473510525582[79] = 0.0;
   out_4360040473510525582[80] = 1.0;
}
void f_fun(double *state, double dt, double *out_3297278444726447160) {
   out_3297278444726447160[0] = state[0];
   out_3297278444726447160[1] = state[1];
   out_3297278444726447160[2] = state[2];
   out_3297278444726447160[3] = state[3];
   out_3297278444726447160[4] = state[4];
   out_3297278444726447160[5] = dt*(stiffness_front*(-state[2] - state[3] + state[7])*state[0]/state[1] + (-stiffness_front*state[0] - stiffness_rear*state[0])*state[5]/state[4] + ((-center_to_front*stiffness_front*state[0] + center_to_rear*stiffness_rear*state[0])/state[4] - state[4])*state[6] - 9.8100000000000005*state[8]) + state[5];
   out_3297278444726447160[6] = dt*(center_to_front*stiffness_front*(-state[2] - state[3] + state[7])*state[0]/(rotational_inertia*state[1]) + (-center_to_front*stiffness_front*state[0] + center_to_rear*stiffness_rear*state[0])*state[5]/(rotational_inertia*state[4]) + (-pow(center_to_front, 2)*stiffness_front*state[0] - pow(center_to_rear, 2)*stiffness_rear*state[0])*state[6]/(rotational_inertia*state[4])) + state[6];
   out_3297278444726447160[7] = state[7];
   out_3297278444726447160[8] = state[8];
}
void F_fun(double *state, double dt, double *out_1976873031476624475) {
   out_1976873031476624475[0] = 1;
   out_1976873031476624475[1] = 0;
   out_1976873031476624475[2] = 0;
   out_1976873031476624475[3] = 0;
   out_1976873031476624475[4] = 0;
   out_1976873031476624475[5] = 0;
   out_1976873031476624475[6] = 0;
   out_1976873031476624475[7] = 0;
   out_1976873031476624475[8] = 0;
   out_1976873031476624475[9] = 0;
   out_1976873031476624475[10] = 1;
   out_1976873031476624475[11] = 0;
   out_1976873031476624475[12] = 0;
   out_1976873031476624475[13] = 0;
   out_1976873031476624475[14] = 0;
   out_1976873031476624475[15] = 0;
   out_1976873031476624475[16] = 0;
   out_1976873031476624475[17] = 0;
   out_1976873031476624475[18] = 0;
   out_1976873031476624475[19] = 0;
   out_1976873031476624475[20] = 1;
   out_1976873031476624475[21] = 0;
   out_1976873031476624475[22] = 0;
   out_1976873031476624475[23] = 0;
   out_1976873031476624475[24] = 0;
   out_1976873031476624475[25] = 0;
   out_1976873031476624475[26] = 0;
   out_1976873031476624475[27] = 0;
   out_1976873031476624475[28] = 0;
   out_1976873031476624475[29] = 0;
   out_1976873031476624475[30] = 1;
   out_1976873031476624475[31] = 0;
   out_1976873031476624475[32] = 0;
   out_1976873031476624475[33] = 0;
   out_1976873031476624475[34] = 0;
   out_1976873031476624475[35] = 0;
   out_1976873031476624475[36] = 0;
   out_1976873031476624475[37] = 0;
   out_1976873031476624475[38] = 0;
   out_1976873031476624475[39] = 0;
   out_1976873031476624475[40] = 1;
   out_1976873031476624475[41] = 0;
   out_1976873031476624475[42] = 0;
   out_1976873031476624475[43] = 0;
   out_1976873031476624475[44] = 0;
   out_1976873031476624475[45] = dt*(stiffness_front*(-state[2] - state[3] + state[7])/state[1] + (-stiffness_front - stiffness_rear)*state[5]/state[4] + (-center_to_front*stiffness_front + center_to_rear*stiffness_rear)*state[6]/state[4]);
   out_1976873031476624475[46] = -dt*stiffness_front*(-state[2] - state[3] + state[7])*state[0]/pow(state[1], 2);
   out_1976873031476624475[47] = -dt*stiffness_front*state[0]/state[1];
   out_1976873031476624475[48] = -dt*stiffness_front*state[0]/state[1];
   out_1976873031476624475[49] = dt*(-(-stiffness_front*state[0] - stiffness_rear*state[0])*state[5]/pow(state[4], 2) + (-(-center_to_front*stiffness_front*state[0] + center_to_rear*stiffness_rear*state[0])/pow(state[4], 2) - 1)*state[6]);
   out_1976873031476624475[50] = dt*(-stiffness_front*state[0] - stiffness_rear*state[0])/state[4] + 1;
   out_1976873031476624475[51] = dt*((-center_to_front*stiffness_front*state[0] + center_to_rear*stiffness_rear*state[0])/state[4] - state[4]);
   out_1976873031476624475[52] = dt*stiffness_front*state[0]/state[1];
   out_1976873031476624475[53] = -9.8100000000000005*dt;
   out_1976873031476624475[54] = dt*(center_to_front*stiffness_front*(-state[2] - state[3] + state[7])/(rotational_inertia*state[1]) + (-center_to_front*stiffness_front + center_to_rear*stiffness_rear)*state[5]/(rotational_inertia*state[4]) + (-pow(center_to_front, 2)*stiffness_front - pow(center_to_rear, 2)*stiffness_rear)*state[6]/(rotational_inertia*state[4]));
   out_1976873031476624475[55] = -center_to_front*dt*stiffness_front*(-state[2] - state[3] + state[7])*state[0]/(rotational_inertia*pow(state[1], 2));
   out_1976873031476624475[56] = -center_to_front*dt*stiffness_front*state[0]/(rotational_inertia*state[1]);
   out_1976873031476624475[57] = -center_to_front*dt*stiffness_front*state[0]/(rotational_inertia*state[1]);
   out_1976873031476624475[58] = dt*(-(-center_to_front*stiffness_front*state[0] + center_to_rear*stiffness_rear*state[0])*state[5]/(rotational_inertia*pow(state[4], 2)) - (-pow(center_to_front, 2)*stiffness_front*state[0] - pow(center_to_rear, 2)*stiffness_rear*state[0])*state[6]/(rotational_inertia*pow(state[4], 2)));
   out_1976873031476624475[59] = dt*(-center_to_front*stiffness_front*state[0] + center_to_rear*stiffness_rear*state[0])/(rotational_inertia*state[4]);
   out_1976873031476624475[60] = dt*(-pow(center_to_front, 2)*stiffness_front*state[0] - pow(center_to_rear, 2)*stiffness_rear*state[0])/(rotational_inertia*state[4]) + 1;
   out_1976873031476624475[61] = center_to_front*dt*stiffness_front*state[0]/(rotational_inertia*state[1]);
   out_1976873031476624475[62] = 0;
   out_1976873031476624475[63] = 0;
   out_1976873031476624475[64] = 0;
   out_1976873031476624475[65] = 0;
   out_1976873031476624475[66] = 0;
   out_1976873031476624475[67] = 0;
   out_1976873031476624475[68] = 0;
   out_1976873031476624475[69] = 0;
   out_1976873031476624475[70] = 1;
   out_1976873031476624475[71] = 0;
   out_1976873031476624475[72] = 0;
   out_1976873031476624475[73] = 0;
   out_1976873031476624475[74] = 0;
   out_1976873031476624475[75] = 0;
   out_1976873031476624475[76] = 0;
   out_1976873031476624475[77] = 0;
   out_1976873031476624475[78] = 0;
   out_1976873031476624475[79] = 0;
   out_1976873031476624475[80] = 1;
}
void h_25(double *state, double *unused, double *out_586687209210403748) {
   out_586687209210403748[0] = state[6];
}
void H_25(double *state, double *unused, double *out_2030208376286870210) {
   out_2030208376286870210[0] = 0;
   out_2030208376286870210[1] = 0;
   out_2030208376286870210[2] = 0;
   out_2030208376286870210[3] = 0;
   out_2030208376286870210[4] = 0;
   out_2030208376286870210[5] = 0;
   out_2030208376286870210[6] = 1;
   out_2030208376286870210[7] = 0;
   out_2030208376286870210[8] = 0;
}
void h_24(double *state, double *unused, double *out_4302415518301647924) {
   out_4302415518301647924[0] = state[4];
   out_4302415518301647924[1] = state[5];
}
void H_24(double *state, double *unused, double *out_147006047320279763) {
   out_147006047320279763[0] = 0;
   out_147006047320279763[1] = 0;
   out_147006047320279763[2] = 0;
   out_147006047320279763[3] = 0;
   out_147006047320279763[4] = 1;
   out_147006047320279763[5] = 0;
   out_147006047320279763[6] = 0;
   out_147006047320279763[7] = 0;
   out_147006047320279763[8] = 0;
   out_147006047320279763[9] = 0;
   out_147006047320279763[10] = 0;
   out_147006047320279763[11] = 0;
   out_147006047320279763[12] = 0;
   out_147006047320279763[13] = 0;
   out_147006047320279763[14] = 1;
   out_147006047320279763[15] = 0;
   out_147006047320279763[16] = 0;
   out_147006047320279763[17] = 0;
}
void h_30(double *state, double *unused, double *out_8551030075473447434) {
   out_8551030075473447434[0] = state[4];
}
void H_30(double *state, double *unused, double *out_488124582220378417) {
   out_488124582220378417[0] = 0;
   out_488124582220378417[1] = 0;
   out_488124582220378417[2] = 0;
   out_488124582220378417[3] = 0;
   out_488124582220378417[4] = 1;
   out_488124582220378417[5] = 0;
   out_488124582220378417[6] = 0;
   out_488124582220378417[7] = 0;
   out_488124582220378417[8] = 0;
}
void h_26(double *state, double *unused, double *out_7864643975287975416) {
   out_7864643975287975416[0] = state[7];
}
void H_26(double *state, double *unused, double *out_5771711695160926434) {
   out_5771711695160926434[0] = 0;
   out_5771711695160926434[1] = 0;
   out_5771711695160926434[2] = 0;
   out_5771711695160926434[3] = 0;
   out_5771711695160926434[4] = 0;
   out_5771711695160926434[5] = 0;
   out_5771711695160926434[6] = 0;
   out_5771711695160926434[7] = 1;
   out_5771711695160926434[8] = 0;
}
void h_27(double *state, double *unused, double *out_5588360476871249393) {
   out_5588360476871249393[0] = state[3];
}
void H_27(double *state, double *unused, double *out_4334310635230535191) {
   out_4334310635230535191[0] = 0;
   out_4334310635230535191[1] = 0;
   out_4334310635230535191[2] = 0;
   out_4334310635230535191[3] = 1;
   out_4334310635230535191[4] = 0;
   out_4334310635230535191[5] = 0;
   out_4334310635230535191[6] = 0;
   out_4334310635230535191[7] = 0;
   out_4334310635230535191[8] = 0;
}
void h_29(double *state, double *unused, double *out_8536086467226734354) {
   out_8536086467226734354[0] = state[1];
}
void H_29(double *state, double *unused, double *out_6047673362100086224) {
   out_6047673362100086224[0] = 0;
   out_6047673362100086224[1] = 1;
   out_6047673362100086224[2] = 0;
   out_6047673362100086224[3] = 0;
   out_6047673362100086224[4] = 0;
   out_6047673362100086224[5] = 0;
   out_6047673362100086224[6] = 0;
   out_6047673362100086224[7] = 0;
   out_6047673362100086224[8] = 0;
}
void h_28(double *state, double *unused, double *out_4638386484934919195) {
   out_4638386484934919195[0] = state[0];
}
void H_28(double *state, double *unused, double *out_4084043090534759973) {
   out_4084043090534759973[0] = 1;
   out_4084043090534759973[1] = 0;
   out_4084043090534759973[2] = 0;
   out_4084043090534759973[3] = 0;
   out_4084043090534759973[4] = 0;
   out_4084043090534759973[5] = 0;
   out_4084043090534759973[6] = 0;
   out_4084043090534759973[7] = 0;
   out_4084043090534759973[8] = 0;
}
void h_31(double *state, double *unused, double *out_7935642044963756627) {
   out_7935642044963756627[0] = state[8];
}
void H_31(double *state, double *unused, double *out_1999562414409909782) {
   out_1999562414409909782[0] = 0;
   out_1999562414409909782[1] = 0;
   out_1999562414409909782[2] = 0;
   out_1999562414409909782[3] = 0;
   out_1999562414409909782[4] = 0;
   out_1999562414409909782[5] = 0;
   out_1999562414409909782[6] = 0;
   out_1999562414409909782[7] = 0;
   out_1999562414409909782[8] = 1;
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

void car_update_25(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_25, H_25, NULL, in_z, in_R, in_ea, MAHA_THRESH_25);
}
void car_update_24(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<2, 3, 0>(in_x, in_P, h_24, H_24, NULL, in_z, in_R, in_ea, MAHA_THRESH_24);
}
void car_update_30(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_30, H_30, NULL, in_z, in_R, in_ea, MAHA_THRESH_30);
}
void car_update_26(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_26, H_26, NULL, in_z, in_R, in_ea, MAHA_THRESH_26);
}
void car_update_27(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_27, H_27, NULL, in_z, in_R, in_ea, MAHA_THRESH_27);
}
void car_update_29(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_29, H_29, NULL, in_z, in_R, in_ea, MAHA_THRESH_29);
}
void car_update_28(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_28, H_28, NULL, in_z, in_R, in_ea, MAHA_THRESH_28);
}
void car_update_31(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<1, 3, 0>(in_x, in_P, h_31, H_31, NULL, in_z, in_R, in_ea, MAHA_THRESH_31);
}
void car_err_fun(double *nom_x, double *delta_x, double *out_1093985908857883360) {
  err_fun(nom_x, delta_x, out_1093985908857883360);
}
void car_inv_err_fun(double *nom_x, double *true_x, double *out_5717689682586569017) {
  inv_err_fun(nom_x, true_x, out_5717689682586569017);
}
void car_H_mod_fun(double *state, double *out_4360040473510525582) {
  H_mod_fun(state, out_4360040473510525582);
}
void car_f_fun(double *state, double dt, double *out_3297278444726447160) {
  f_fun(state,  dt, out_3297278444726447160);
}
void car_F_fun(double *state, double dt, double *out_1976873031476624475) {
  F_fun(state,  dt, out_1976873031476624475);
}
void car_h_25(double *state, double *unused, double *out_586687209210403748) {
  h_25(state, unused, out_586687209210403748);
}
void car_H_25(double *state, double *unused, double *out_2030208376286870210) {
  H_25(state, unused, out_2030208376286870210);
}
void car_h_24(double *state, double *unused, double *out_4302415518301647924) {
  h_24(state, unused, out_4302415518301647924);
}
void car_H_24(double *state, double *unused, double *out_147006047320279763) {
  H_24(state, unused, out_147006047320279763);
}
void car_h_30(double *state, double *unused, double *out_8551030075473447434) {
  h_30(state, unused, out_8551030075473447434);
}
void car_H_30(double *state, double *unused, double *out_488124582220378417) {
  H_30(state, unused, out_488124582220378417);
}
void car_h_26(double *state, double *unused, double *out_7864643975287975416) {
  h_26(state, unused, out_7864643975287975416);
}
void car_H_26(double *state, double *unused, double *out_5771711695160926434) {
  H_26(state, unused, out_5771711695160926434);
}
void car_h_27(double *state, double *unused, double *out_5588360476871249393) {
  h_27(state, unused, out_5588360476871249393);
}
void car_H_27(double *state, double *unused, double *out_4334310635230535191) {
  H_27(state, unused, out_4334310635230535191);
}
void car_h_29(double *state, double *unused, double *out_8536086467226734354) {
  h_29(state, unused, out_8536086467226734354);
}
void car_H_29(double *state, double *unused, double *out_6047673362100086224) {
  H_29(state, unused, out_6047673362100086224);
}
void car_h_28(double *state, double *unused, double *out_4638386484934919195) {
  h_28(state, unused, out_4638386484934919195);
}
void car_H_28(double *state, double *unused, double *out_4084043090534759973) {
  H_28(state, unused, out_4084043090534759973);
}
void car_h_31(double *state, double *unused, double *out_7935642044963756627) {
  h_31(state, unused, out_7935642044963756627);
}
void car_H_31(double *state, double *unused, double *out_1999562414409909782) {
  H_31(state, unused, out_1999562414409909782);
}
void car_predict(double *in_x, double *in_P, double *in_Q, double dt) {
  predict(in_x, in_P, in_Q, dt);
}
void car_set_rotational_inertia(double x) {
  set_rotational_inertia(x);
}
void car_set_center_to_front(double x) {
  set_center_to_front(x);
}
void car_set_center_to_rear(double x) {
  set_center_to_rear(x);
}
void car_set_stiffness_front(double x) {
  set_stiffness_front(x);
}
void car_set_stiffness_rear(double x) {
  set_stiffness_rear(x);
}
}

const EKF car = {
  .name = "car",
  .kinds = { 25, 24, 30, 26, 27, 29, 28, 31 },
  .feature_kinds = {  },
  .f_fun = car_f_fun,
  .F_fun = car_F_fun,
  .err_fun = car_err_fun,
  .inv_err_fun = car_inv_err_fun,
  .H_mod_fun = car_H_mod_fun,
  .predict = car_predict,
  .hs = {
    { 25, car_h_25 },
    { 24, car_h_24 },
    { 30, car_h_30 },
    { 26, car_h_26 },
    { 27, car_h_27 },
    { 29, car_h_29 },
    { 28, car_h_28 },
    { 31, car_h_31 },
  },
  .Hs = {
    { 25, car_H_25 },
    { 24, car_H_24 },
    { 30, car_H_30 },
    { 26, car_H_26 },
    { 27, car_H_27 },
    { 29, car_H_29 },
    { 28, car_H_28 },
    { 31, car_H_31 },
  },
  .updates = {
    { 25, car_update_25 },
    { 24, car_update_24 },
    { 30, car_update_30 },
    { 26, car_update_26 },
    { 27, car_update_27 },
    { 29, car_update_29 },
    { 28, car_update_28 },
    { 31, car_update_31 },
  },
  .Hes = {
  },
  .sets = {
    { "rotational_inertia", car_set_rotational_inertia },
    { "center_to_front", car_set_center_to_front },
    { "center_to_rear", car_set_center_to_rear },
    { "stiffness_front", car_set_stiffness_front },
    { "stiffness_rear", car_set_stiffness_rear },
  },
  .extra_routines = {
  },
};

ekf_lib_init(car)
