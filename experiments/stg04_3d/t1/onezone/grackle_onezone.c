/* One-zone Grackle driver for T1 (run sheet runsheets/t1-xh2-step0.md; the table-free Grackle
   cooling check, Request 4 decision 1). Built in T1's build step against the T1 Grackle 3.4.0
   install, with that install's own compiler; written here, not compiled here.

   Usage: grackle_onezone PARAMS TABLE OUT
          grackle_onezone PARAMS --temperature OUT RESULT
   The second form rebuilds each recorded row of OUT from its columns alone (fractions, n_H and
   the specific energy) and writes Grackle's calculate_temperature of it, "row T", to RESULT:
   check c2 of the run sheet (the recorded T against the recorded composition, to 1e-10).

   PARAMS, one "key value" per line ('#' starts a comment):
     grackle.<name> <value>   any Grackle int or double parameter, by its own name
     units.density|length|time <value>   proper units (comoving_coordinates = 0, a_units = 1)
     init.nH init.T init.z init.x_HII init.x_HM init.x_H2 init.x_H2II   the start state
     init.x_HeII init.x_HeIII   optional (0): helium ions per H nucleus, for an inherited start
     driver.gamma_work <value>   the constant gamma of the work term (5/3)
     driver.rate_conversion 1|0  multiply the table's k27 and k28 (s^-1) by time_units
     driver.rate_check 1|0       also write the algebraic H2+ source S and sink D
   TABLE, one step per line: t_end_s nH z T_K(-1 = responds) k27_s k28_s
   OUT: a header line, then one line per state (the start, then after each step); T_pre is
   Grackle's temperature just before solve_chemistry (after the work term and any prescribed
   temperature), T the temperature after it; k27_code and k28_code are the photo-rates Grackle
   held over the step that ended at the row (code units).
   OUT.params: every Grackle parameter as the driver set it, "type name value".

   One step (right-point): scale every species, the total density and the specific energy by
   the density ratio (energy by ratio^(gamma_work - 1)); set a_value = 1/(1 + z), k27 and k28;
   with T prescribed, set the energy so Grackle's temperature equals it; solve_chemistry over
   the step; record. Species are mass densities in units of m_H (density_units = m_H), the
   electron field as Grackle defines it. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <grackle.h>

#define MAXLINE 512

static void die(const char *msg, const char *what) {
  fprintf(stderr, "grackle_onezone: %s%s%s\n", msg, what ? ": " : "", what ? what : "");
  exit(2);
}

typedef struct {
  double nH, T, z, x_HII, x_HM, x_H2, x_H2II, x_HeII, x_HeIII;
  double gamma_work;
  int rate_conversion, rate_check;
  double density_units, length_units, time_units;
  int have[10];
} driver_input;

static void set_param(chemistry_data *c, const char *name, const char *value) {
  int *ip = local_chemistry_data_access_int(c, name);
  if (ip) { char *end; long v = strtol(value, &end, 10); if (*end) die("not an integer", name);
            *ip = (int) v; return; }
  double *dp = local_chemistry_data_access_double(c, name);
  if (dp) { char *end; double v = strtod(value, &end); if (*end) die("not a number", name);
            *dp = v; return; }
  die("no such Grackle parameter", name);
}

static double num(const char *key, const char *value) {
  char *end; double v = strtod(value, &end);
  if (*end || !isfinite(v)) die("not a finite number", key);
  return v;
}

static void read_params(const char *path, chemistry_data *c, driver_input *d) {
  FILE *f = fopen(path, "r");
  if (!f) die("cannot open", path);
  char line[MAXLINE], key[MAXLINE], value[MAXLINE];
  memset(d, 0, sizeof(*d));
  d->gamma_work = 5.0 / 3.0;
  d->rate_conversion = 1;
  while (fgets(line, sizeof line, f)) {
    char *hash = strchr(line, '#');
    if (hash) *hash = '\0';
    if (sscanf(line, "%s %s", key, value) != 2) continue;
    if (!strncmp(key, "grackle.", 8)) { set_param(c, key + 8, value); continue; }
    if (!strcmp(key, "units.density")) { d->density_units = num(key, value); d->have[0] = 1; }
    else if (!strcmp(key, "units.length")) { d->length_units = num(key, value); d->have[1] = 1; }
    else if (!strcmp(key, "units.time")) { d->time_units = num(key, value); d->have[2] = 1; }
    else if (!strcmp(key, "init.nH")) { d->nH = num(key, value); d->have[3] = 1; }
    else if (!strcmp(key, "init.T")) { d->T = num(key, value); d->have[4] = 1; }
    else if (!strcmp(key, "init.z")) { d->z = num(key, value); d->have[5] = 1; }
    else if (!strcmp(key, "init.x_HII")) { d->x_HII = num(key, value); d->have[6] = 1; }
    else if (!strcmp(key, "init.x_HM")) { d->x_HM = num(key, value); d->have[7] = 1; }
    else if (!strcmp(key, "init.x_H2")) { d->x_H2 = num(key, value); d->have[8] = 1; }
    else if (!strcmp(key, "init.x_H2II")) { d->x_H2II = num(key, value); d->have[9] = 1; }
    else if (!strcmp(key, "init.x_HeII")) d->x_HeII = num(key, value);
    else if (!strcmp(key, "init.x_HeIII")) d->x_HeIII = num(key, value);
    else if (!strcmp(key, "driver.gamma_work")) d->gamma_work = num(key, value);
    else if (!strcmp(key, "driver.rate_conversion")) d->rate_conversion = (int) num(key, value);
    else if (!strcmp(key, "driver.rate_check")) d->rate_check = (int) num(key, value);
    else die("unknown key", key);
  }
  fclose(f);
  for (int i = 0; i < 10; i++)
    if (!d->have[i]) die("a units. or init. key is missing", NULL);
}

static void write_params(const char *path, chemistry_data *c) {
  FILE *f = fopen(path, "w");
  if (!f) die("cannot write", path);
  for (unsigned int i = 0; i < grackle_num_params("int"); i++) {
    const char *n = param_name_int(i);
    fprintf(f, "int %s %d\n", n, *local_chemistry_data_access_int(c, n));
  }
  for (unsigned int i = 0; i < grackle_num_params("double"); i++) {
    const char *n = param_name_double(i);
    fprintf(f, "double %s %.17g\n", n, *local_chemistry_data_access_double(c, n));
  }
  for (unsigned int i = 0; i < grackle_num_params("string"); i++) {
    const char *n = param_name_string(i);
    char **s = local_chemistry_data_access_string(c, n);
    fprintf(f, "string %s %s\n", n, (s && *s) ? *s : "(null)");
  }
  if (fclose(f)) die("cannot write", path);
}

/* one cell */
static gr_float rho, HI, HII, HM, HeI, HeII, HeIII, H2I, H2II, DI, DII, HDI, de, eint;
static gr_float vx, vy, vz, metal, dust, tcool, temp;

static void bind_fields(grackle_field_data *g, int *dim, int *start, int *end) {
  memset(g, 0, sizeof(*g));
  g->grid_rank = 1; g->grid_dimension = dim; g->grid_start = start; g->grid_end = end;
  g->grid_dx = 0.0;
  g->density = &rho; g->HI_density = &HI; g->HII_density = &HII; g->HM_density = &HM;
  g->HeI_density = &HeI; g->HeII_density = &HeII; g->HeIII_density = &HeIII;
  g->H2I_density = &H2I; g->H2II_density = &H2II; g->DI_density = &DI;
  g->DII_density = &DII; g->HDI_density = &HDI; g->e_density = &de;
  g->metal_density = &metal; g->dust_density = &dust; g->internal_energy = &eint;
  g->x_velocity = &vx; g->y_velocity = &vy; g->z_velocity = &vz;
}

static double temperature(chemistry_data *c, chemistry_data_storage *r, code_units *u,
                          grackle_field_data *g) {
  if (local_calculate_temperature(c, r, u, g, &temp) != GR_SUCCESS) die("temperature failed", NULL);
  return (double) temp;
}

static void set_temperature(chemistry_data *c, chemistry_data_storage *r, code_units *u,
                            grackle_field_data *g, double T) {
  for (int it = 0; it < 50; it++) {
    double now = temperature(c, r, u, g);
    if (!(now > 0)) die("nonpositive temperature", NULL);
    if (fabs(now / T - 1.0) < 1e-13) return;
    eint *= T / now;
  }
  die("the prescribed temperature was not reached", NULL);
}

/* Grackle's linear interpolation in log T (solve_rate_cool_g.F:1208-1227) */
static double rate(const double *table, const chemistry_data *c, double T) {
  int n = c->NumberOfTemperatureBins;
  double l0 = log(c->TemperatureStart), l9 = log(c->TemperatureEnd);
  double dl = (l9 - l0) / (double) (n - 1);
  double lt = fmin(fmax(log(T), l0), l9);
  int ix = (int) ((lt - l0) / dl) + 1;
  if (ix < 1) ix = 1;
  if (ix > n - 1) ix = n - 1;
  double t1 = l0 + (ix - 1) * dl, t2 = l0 + ix * dl;
  double tdef = (lt - t1) / (t2 - t1);
  return table[ix - 1] + (table[ix] - table[ix - 1]) * tdef;   /* 0-based arrays */
}

static void cooling_times(chemistry_data *c, chemistry_data_storage *r, code_units *u,
                          grackle_field_data *g, double *on, double *off) {
  int saved = c->ih2co;
  if (local_calculate_cooling_time(c, r, u, g, &tcool) != GR_SUCCESS) die("cooling time", NULL);
  *on = (double) tcool;
  c->ih2co = 0;
  if (local_calculate_cooling_time(c, r, u, g, &tcool) != GR_SUCCESS) die("cooling time", NULL);
  *off = (double) tcool;
  c->ih2co = saved;
}

static void write_row(FILE *f, int row, double t, double z, double nH, double Ttarget,
                      double Tpre, chemistry_data *c, chemistry_data_storage *r, code_units *u,
                      grackle_field_data *g, int rate_check) {
  double T = temperature(c, r, u, g), on, off, S = NAN, D = NAN;
  cooling_times(c, r, u, g, &on, &off);
  if (rate_check) {
    S = 2.0 * (rate(r->k9, c, T) * HI * HII + rate(r->k11, c, T) * H2I / 2.0 * HII
               + rate(r->k17, c, T) * HM * HII + r->k29 * H2I);
    D = rate(r->k10, c, T) * HI + rate(r->k18, c, T) * de + rate(r->k19, c, T) * HM
        + r->k28 + r->k30;
  }
  fprintf(f, "%d %.17g %.17g %.17g %.17g %.17g %.17g", row, t, z, nH, Ttarget, Tpre, T);
  double n = nH;   /* fractions per hydrogen nucleus */
  fprintf(f, " %.17g %.17g %.17g %.17g %.17g %.17g", HI / n, HII / n, HM / n, H2I / (2 * n),
          H2II / (2 * n), de / n);
  fprintf(f, " %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n", HeI / (4 * n),
          HeII / (4 * n), HeIII / (4 * n), (double) eint, on, off, S, D, r->k27, r->k28);
}

#define NCOL 23
static const char *HEADER = "row t_s z nH T_target T_pre T x_HI x_HII x_HM x_H2 x_H2II x_e "
                            "x_HeI x_HeII x_HeIII e_code tcool_on_code tcool_off_code S D k27_code k28_code";

/* check c2: each recorded row rebuilt from its own columns, and Grackle's temperature of it */
static int recompute_temperatures(chemistry_data *c, chemistry_data_storage *r, code_units *u,
                                  const char *in, const char *res) {
  FILE *f = fopen(in, "r"), *o = fopen(res, "w");
  if (!f) die("cannot open", in);
  if (!o) die("cannot write", res);
  static char line[8192];
  if (!fgets(line, sizeof line, f)) die("an empty output", in);
  line[strcspn(line, "\n")] = '\0';
  if (strcmp(line, HEADER)) die("not this driver's output", in);
  int dim = 1, start = 0, end = 0;
  grackle_field_data g;
  bind_fields(&g, &dim, &start, &end);
  double X = c->HydrogenFractionByMass;
  while (fgets(line, sizeof line, f)) {
    double v[NCOL];
    char *p = line, *q;
    int k;
    for (k = 0; k < NCOL; k++) { v[k] = strtod(p, &q); if (q == p) break; p = q; }
    if (k != NCOL) die("a malformed output row", line);
    double n = v[3];
    HI = v[7] * n; HII = v[8] * n; HM = v[9] * n; H2I = 2 * n * v[10]; H2II = 2 * n * v[11];
    de = v[12] * n; HeI = 4 * n * v[13]; HeII = 4 * n * v[14]; HeIII = 4 * n * v[15];
    rho = n / X; eint = v[16];
    DI = c->DeuteriumToHydrogenRatio * HI; DII = c->DeuteriumToHydrogenRatio * HII; HDI = 0;
    vx = vy = vz = 0; metal = 0; dust = 0;
    u->a_value = 1.0 / (1.0 + v[2]);
    fprintf(o, "%d %.17g\n", (int) v[0], temperature(c, r, u, &g));
  }
  fclose(f);
  if (fclose(o)) die("cannot write", res);
  return 0;
}

int main(int argc, char **argv) {
  int tmode = argc == 5 && !strcmp(argv[2], "--temperature");
  if (argc != 4 && !tmode) die("usage: grackle_onezone PARAMS TABLE OUT | PARAMS --temperature OUT RESULT", NULL);
  chemistry_data c;
  chemistry_data_storage r;
  driver_input d;
  if (set_default_chemistry_parameters(&c) != GR_SUCCESS) die("default parameters", NULL);
  read_params(argv[1], &c, &d);
  if (c.UVbackground != 0 || c.metal_cooling != 0) die("this driver sets no data file", NULL);
  code_units u;
  u.comoving_coordinates = 0;
  u.density_units = d.density_units; u.length_units = d.length_units;
  u.time_units = d.time_units; u.velocity_units = d.length_units / d.time_units;
  u.a_units = 1.0; u.a_value = 1.0 / (1.0 + d.z);
  grackle_verbose = 1;     /* Grackle prints its own parameter listing at initialization */
  if (local_initialize_chemistry_data(&c, &r, &u) != GR_SUCCESS) die("initialization", NULL);
  if (tmode) {
    int rc = recompute_temperatures(&c, &r, &u, argv[3], argv[4]);
    local_free_chemistry_data(&c, &r);
    return rc;
  }
  char pp[MAXLINE];
  snprintf(pp, sizeof pp, "%s.params", argv[3]);
  write_params(pp, &c);

  int dim = 1, start = 0, end = 0;
  grackle_field_data g;
  bind_fields(&g, &dim, &start, &end);
  double X = c.HydrogenFractionByMass, nH = d.nH;
  rho = nH / X;
  HII = nH * d.x_HII; HM = nH * d.x_HM; H2I = 2 * nH * d.x_H2; H2II = 2 * nH * d.x_H2II;
  HI = X * rho - HII - HM - H2I - H2II;
  HeII = 4 * nH * d.x_HeII; HeIII = 4 * nH * d.x_HeIII;
  HeI = (1 - X) * rho - HeII - HeIII;
  DI = c.DeuteriumToHydrogenRatio * HI; DII = c.DeuteriumToHydrogenRatio * HII; HDI = 0;
  de = HII - HM + H2II / 2.0 + HeII / 4.0 + HeIII / 2.0;
  if (!(HI >= 0) || !(de >= 0) || !(HeI >= 0) || !(HeII >= 0) || !(HeIII >= 0)) die("the start state has negative HI or free electrons", NULL);
  double charge = HII + H2II / 2.0 + HeII / 4.0 + 2 * HeIII / 4.0 - HM - de;
  if (fabs(charge) > 1e-12 * nH) die("the start state is not neutral", NULL);
  vx = vy = vz = 0; metal = 0; dust = 0;
  eint = 1.0;
  set_temperature(&c, &r, &u, &g, d.T);

  FILE *tab = fopen(argv[2], "r"), *out = fopen(argv[3], "w");
  if (!tab) die("cannot open", argv[2]);
  if (!out) die("cannot write", argv[3]);
  fprintf(out, "%s\n", HEADER);
  double t = 0, z = d.z;
  write_row(out, 0, t, z, nH, d.T, temperature(&c, &r, &u, &g), &c, &r, &u, &g, d.rate_check);
  char line[MAXLINE];
  int row = 0;
  while (fgets(line, sizeof line, tab)) {
    double t1, n1, z1, T1, k27, k28;
    if (line[0] == '#' || line[0] == '\n') continue;
    if (sscanf(line, "%lf %lf %lf %lf %lf %lf", &t1, &n1, &z1, &T1, &k27, &k28) != 6)
      die("a malformed table row", line);
    if (!(t1 > t) || !(n1 > 0) || !(z1 >= 0)) die("a table row goes back in time or is invalid", line);
    double ratio = n1 / nH;
    if (ratio != 1.0) {
      rho *= ratio; HI *= ratio; HII *= ratio; HM *= ratio; HeI *= ratio; HeII *= ratio;
      HeIII *= ratio; H2I *= ratio; H2II *= ratio; DI *= ratio; DII *= ratio; HDI *= ratio;
      de *= ratio;
      eint *= pow(ratio, d.gamma_work - 1.0);
    }
    nH = n1; z = z1;
    u.a_value = 1.0 / (1.0 + z);
    double conv = d.rate_conversion ? u.time_units : 1.0;
    r.k27 = k27 * conv; r.k28 = k28 * conv;
    if (T1 > 0) set_temperature(&c, &r, &u, &g, T1);
    double Tpre = temperature(&c, &r, &u, &g);
    if (local_solve_chemistry(&c, &r, &u, &g, (t1 - t) / u.time_units) != GR_SUCCESS)
      die("solve_chemistry failed", line);
    t = t1;
    write_row(out, ++row, t, z, nH, T1, Tpre, &c, &r, &u, &g, d.rate_check);
  }
  fclose(tab);
  if (fclose(out)) die("cannot write", argv[3]);
  local_free_chemistry_data(&c, &r);
  return 0;
}
