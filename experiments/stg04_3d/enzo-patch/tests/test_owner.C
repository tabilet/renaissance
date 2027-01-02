/* Standalone test of the patch's Stg04FloorLogOwner.h (floor log revision 3, §2.4): the ownership
   rule, the face-checked cell lookup, the particle arrays' check and the whole classification
   path. g++ -I<enzo src> test_owner.C && ./a.out (exit 0 when every case holds). */
#include <math.h>
#include <stdio.h>
#include "Stg04FloorLogOwner.h"

static int fails = 0;
static void expect(const char *what, int got, int want)
{
  printf("%-52s %s\n", what, got == want ? "ok" : "FAIL");
  if (got != want) fails++;
}

int main()
{
  typedef double P;
  const P dl[3] = {0, 0, 0}, dr[3] = {1, 1, 1};
  /* two grids side by side in x, touching at 0.5; a third overlapping grid for the two-owner case */
  P left[3][3] = {{0, 0, 0}, {0.5, 0, 0}, {0.25, 0, 0}};
  P right[3][3] = {{0.5, 1, 1}, {1, 1, 1}, {0.75, 1, 1}};
  const int start[3] = {3, 3, 3}, end[3] = {6, 6, 6};
  int act[3] = {4, 4, 4}, ghost[3] = {2, 4, 4};
  P x[3] = {0.3, 0.5, 0.5};
  expect("one owner, the holder", Stg04OwnerProven<P>(x, dl, dr, act, start, end, 0, 2, left, right), 1);
  expect("one owner, not the holder (a wrong holder)", Stg04OwnerProven<P>(x, dl, dr, act, start, end, 1, 2, left, right), 0);
  expect("two owners (overlapping grids)", Stg04OwnerProven<P>(x, dl, dr, act, start, end, 0, 3, left, right), 0);
  P gap[3][3] = {{0, 0, 0}, {0.6, 0, 0}};
  P gapr[3][3] = {{0.5, 1, 1}, {1, 1, 1}};
  P xg[3] = {0.55, 0.5, 0.5};
  expect("zero owners (a gap in the list)", Stg04OwnerProven<P>(xg, dl, dr, act, start, end, 0, 2, gap, gapr), 0);
  P xf[3] = {0.5, 0.5, 0.5};
  expect("the exact face: not the left grid's", Stg04OwnerProven<P>(xf, dl, dr, act, start, end, 0, 2, left, right), 0);
  expect("the exact face: the right grid's", Stg04OwnerProven<P>(xf, dl, dr, act, start, end, 1, 2, left, right), 1);
  P xb[3] = {nextafter(0.5, 0.0), 0.5, 0.5};
  expect("the value just below the face: the left grid's", Stg04OwnerProven<P>(xb, dl, dr, act, start, end, 0, 2, left, right), 1);
  expect("the value just below the face: not the right's", Stg04OwnerProven<P>(xb, dl, dr, act, start, end, 1, 2, left, right), 0);
  P xa[3] = {nextafter(0.5, 1.0), 0.5, 0.5};
  expect("the value just above the face: the right grid's", Stg04OwnerProven<P>(xa, dl, dr, act, start, end, 1, 2, left, right), 1);
  P xr[3] = {1.0, 0.5, 0.5};
  expect("the domain's right face (periodic seam): unproven", Stg04OwnerProven<P>(xr, dl, dr, act, start, end, 1, 2, left, right), 0);
  P xn[3] = {nextafter(0.0, -1.0), 0.5, 0.5};
  expect("just below the domain's left face: unproven", Stg04OwnerProven<P>(xn, dl, dr, act, start, end, 0, 2, left, right), 0);
  P x0[3] = {0.0, 0.5, 0.5};
  expect("the domain's left face: the left grid's", Stg04OwnerProven<P>(x0, dl, dr, act, start, end, 0, 2, left, right), 1);
  expect("a ghost cell index: unproven", Stg04OwnerProven<P>(x, dl, dr, ghost, start, end, 0, 2, left, right), 0);
  P xnan[3] = {NAN, 0.5, 0.5};
  expect("a non-finite position: unproven", Stg04OwnerProven<P>(xnan, dl, dr, act, start, end, 0, 2, left, right), 0);

  /* The cell lookup (Dots, Jan 2 13:50 UTC, item 2): a grid [0, 1) with dx = 1/8 and three
     ghosts, the faces built as the native PrepareGridDerivedQuantities builds them. */
  const int n = 14, s0 = 3;
  P w = (1.0 - 0.0) / 8, base = 0.0 - w * P(s0);
  P cle[n], cw[n];
  for (int j = 0; j < n; j++) { cle[j] = base + w * P(j); cw[j] = w; }
  P x4 = nextafter(0.25, 0.0);
  expect("the floor rounds nextafter(0.25, 0) to cell 5", (int) floor((x4 - cle[0]) / cw[0]), 5);
  int cell = -9;
  expect("the faces put it in cell 4", Stg04CellOf<P>(x4, cle, cw, n, &cell) == 1 && cell == 4, 1);
  expect("0.25 itself is in cell 5", Stg04CellOf<P>(P(0.25), cle, cw, n, &cell) == 1 && cell == 5, 1);
  expect("nextafter(0.25, 1) is in cell 5",
         Stg04CellOf<P>(nextafter(0.25, 1.0), cle, cw, n, &cell) == 1 && cell == 5, 1);
  int bad = 0;   /* every face, both representable neighbours and the face itself */
  for (int j = 1; j < n; j++) {
    P f = cle[j];
    if (!(Stg04CellOf<P>(nextafter(f, -1.0), cle, cw, n, &cell) == 1 && cell == j - 1)) bad++;
    if (!(Stg04CellOf<P>(f, cle, cw, n, &cell) == 1 && cell == j)) bad++;
    if (!(Stg04CellOf<P>(nextafter(f, 2.0), cle, cw, n, &cell) == 1 && cell == j)) bad++;
  }
  expect("every face: the value below, the face, the value above", bad, 0);
  expect("below the allocation: a stray", Stg04CellOf<P>(nextafter(cle[0], -1.0), cle, cw, n, &cell), 0);
  P top = cle[n - 1] + cw[n - 1];
  expect("the allocation's right face: a stray", Stg04CellOf<P>(top, cle, cw, n, &cell), 0);
  expect("just inside it: the last cell", Stg04CellOf<P>(nextafter(top, 0.0), cle, cw, n, &cell) == 1 && cell == n - 1, 1);
  expect("a non-finite position", Stg04CellOf<P>(P(NAN), cle, cw, n, &cell), -1);
  P cle2[n];
  for (int j = 0; j < n; j++) cle2[j] = cle[j];
  cle2[6] = cle2[5];
  expect("faces that do not increase: a stop", Stg04CellOf<P>(cle2[5], cle2, cw, n, &cell), -2);

  /* The particle arrays (item 3). */
  int ty[2] = {3, 3};
  long ids[2] = {7, 8};
  P px[2], py[2], pz[2];
  P *pos[3] = {px, py, pz}, *nopos[3] = {px, 0, pz}, *none[3] = {0, 0, 0};
  expect("particles with every array", Stg04ParticleArraysUsable<int, long, P>(2, ty, ids, pos), 1);
  expect("particles without types", Stg04ParticleArraysUsable<int, long, P>(2, (int *) 0, ids, pos), 0);
  expect("particles without IDs", Stg04ParticleArraysUsable<int, long, P>(2, ty, (long *) 0, pos), 0);
  expect("particles without a position array", Stg04ParticleArraysUsable<int, long, P>(2, ty, ids, nopos), 0);
  expect("a genuinely empty grid", Stg04ParticleArraysUsable<int, long, P>(0, (int *) 0, (long *) 0, none), 1);

  /* The whole path, lookup to class, at the face between cells 4 and 5 of the grid above, in a
     4-cube that is the only grid of its level; one of the two cells raised, then the other. */
  struct Map { int raised; int operator()(int i, int, int) const { return i == raised; } };
  P *cles[3] = {cle, cle, cle}, *cws[3] = {cw, cw, cw};
  const int dims[3] = {n, n, n}, st3[3] = {3, 3, 3}, en3[3] = {10, 10, 10};
  P one_l[1][3] = {{0, 0, 0}}, one_r[1][3] = {{1, 1, 1}};
  int cc[3], why = 0;
  P yz = 0.5;
  P xs[3] = {x4, yz, yz}, xf2[3] = {0.25, yz, yz}, xu[3] = {nextafter(0.25, 1.0), yz, yz};
  Map four = {4}, five = {5};
  expect("below the face, cell 4 raised: A", Stg04TracerClass<P>(xs, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, four, cc, &why), 'A');
  expect("below the face, cell 5 raised: N", Stg04TracerClass<P>(xs, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, five, cc, &why), 'N');
  expect("on the face, cell 4 raised: N", Stg04TracerClass<P>(xf2, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, four, cc, &why), 'N');
  expect("on the face, cell 5 raised: A", Stg04TracerClass<P>(xf2, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, five, cc, &why), 'A');
  expect("above the face, cell 5 raised: A", Stg04TracerClass<P>(xu, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, five, cc, &why), 'A');
  /* the holder's right face at 1: the last active cell is 10, the first ghost 11 */
  Map ten = {10}, eleven = {11};
  P xh[3] = {nextafter(1.0, 0.0), yz, yz}, xe[3] = {1.0, yz, yz};
  expect("below the holder's right face, cell 10 raised: A", Stg04TracerClass<P>(xh, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, ten, cc, &why), 'A');
  expect("on the holder's right face, ghost 11 raised: H", Stg04TracerClass<P>(xe, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, eleven, cc, &why), 'H');
  expect("on the holder's right face, nothing there raised: G", Stg04TracerClass<P>(xe, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, ten, cc, &why), 'G');
  P xl[3] = {0.0, yz, yz}, xlb[3] = {nextafter(0.0, -1.0), yz, yz};
  Map three = {3}, two = {2};
  expect("on the holder's left face, cell 3 raised: A", Stg04TracerClass<P>(xl, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, three, cc, &why), 'A');
  expect("just below it, ghost 2 raised: H", Stg04TracerClass<P>(xlb, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, two, cc, &why), 'H');
  P xo[3] = {top, yz, yz};
  expect("outside the allocation: no class, a stray", Stg04TracerClass<P>(xo, cles, cws, dims, st3, en3, dl, dr, 0, 1, one_l, one_r, ten, cc, &why) == 0 && why == 1, 1);
  return fails ? 1 : 0;
}
