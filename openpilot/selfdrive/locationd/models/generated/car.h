#pragma once
#include "rednose/helpers/ekf.h"
extern "C" {
void car_update_25(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_24(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_30(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_26(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_27(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_29(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_28(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_31(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_err_fun(double *nom_x, double *delta_x, double *out_1093985908857883360);
void car_inv_err_fun(double *nom_x, double *true_x, double *out_5717689682586569017);
void car_H_mod_fun(double *state, double *out_4360040473510525582);
void car_f_fun(double *state, double dt, double *out_3297278444726447160);
void car_F_fun(double *state, double dt, double *out_1976873031476624475);
void car_h_25(double *state, double *unused, double *out_586687209210403748);
void car_H_25(double *state, double *unused, double *out_2030208376286870210);
void car_h_24(double *state, double *unused, double *out_4302415518301647924);
void car_H_24(double *state, double *unused, double *out_147006047320279763);
void car_h_30(double *state, double *unused, double *out_8551030075473447434);
void car_H_30(double *state, double *unused, double *out_488124582220378417);
void car_h_26(double *state, double *unused, double *out_7864643975287975416);
void car_H_26(double *state, double *unused, double *out_5771711695160926434);
void car_h_27(double *state, double *unused, double *out_5588360476871249393);
void car_H_27(double *state, double *unused, double *out_4334310635230535191);
void car_h_29(double *state, double *unused, double *out_8536086467226734354);
void car_H_29(double *state, double *unused, double *out_6047673362100086224);
void car_h_28(double *state, double *unused, double *out_4638386484934919195);
void car_H_28(double *state, double *unused, double *out_4084043090534759973);
void car_h_31(double *state, double *unused, double *out_7935642044963756627);
void car_H_31(double *state, double *unused, double *out_1999562414409909782);
void car_predict(double *in_x, double *in_P, double *in_Q, double dt);
void car_set_rotational_inertia(double x);
void car_set_center_to_front(double x);
void car_set_center_to_rear(double x);
void car_set_stiffness_front(double x);
void car_set_stiffness_rear(double x);
}