/* Standalone test of Stg04OwnerProven (floor log revision 3, §2.4), compiled against the patch's
   header: g++ -I<enzo src> test_owner.C && ./a.out (exit 0 when every case holds). */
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
  return fails ? 1 : 0;
}
