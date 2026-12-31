#pragma once
#include "rednose/helpers/ekf.h"
extern "C" {
void pose_update_4(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_update_10(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_update_13(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_update_14(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_err_fun(double *nom_x, double *delta_x, double *out_7703134017512807477);
void pose_inv_err_fun(double *nom_x, double *true_x, double *out_3475276611722761554);
void pose_H_mod_fun(double *state, double *out_7163621179948587032);
void pose_f_fun(double *state, double dt, double *out_6126990946992233058);
void pose_F_fun(double *state, double dt, double *out_9051149552408621394);
void pose_h_4(double *state, double *unused, double *out_2841665720625775371);
void pose_H_4(double *state, double *unused, double *out_1780740486109234310);
void pose_h_10(double *state, double *unused, double *out_3096530836029618195);
void pose_H_10(double *state, double *unused, double *out_648291139148111879);
void pose_h_13(double *state, double *unused, double *out_779956585054119351);
void pose_H_13(double *state, double *unused, double *out_1431533339223098491);
void pose_h_14(double *state, double *unused, double *out_6151109285728117623);
void pose_H_14(double *state, double *unused, double *out_2182500370230250219);
void pose_predict(double *in_x, double *in_P, double *in_Q, double dt);
}