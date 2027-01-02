/* Benchmark of the floor log's exact census (spec §2.5a; plan increment 4), before the census is
   written into Enzo: at each census point every rank sends each tracer it holds, as a 16-byte
   (ID, type, class) record, to the checker rank of its ID's inventory slice (MPI_Alltoall of the
   counts, then MPI_Alltoallv, every return checked); each checker sorts what it received, checks
   it element by element against its slice of the created inventory (IDs 0..N-1 here: every one
   present exactly once, nothing outside the slice), hashes the canonical sorted stream, and the
   root combines the slice digests in slice order. Ownership is a hash of the ID, so nearly every
   record crosses ranks (the worst case for traffic). Prints, per point, the slowest rank's time for
   each phase, the bytes sent, the scratch each rank allocates and the peak resident size.

   mpicxx -O2 -I<enzo src> census_bench.C <enzo src>/Stg04Sha256.C -o census_bench
   mpirun -np P ./census_bench N points [planted] [mode]
     planted: none | dup | xdup | missing | extra
     mode: sort+hash (the spec's construction, the default) | place (each record placed at its
           slot, ID minus the slice's first ID, every slot filled exactly once, no sort and no
           hash) | place+hash (placement, then the slice's digest over the slots in order) */
#include <mpi.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <algorithm>
#include <vector>
#include "Stg04Sha256.h"

struct Rec { int64_t id; int32_t type; int32_t cls; };
static bool operator<(const Rec &a, const Rec &b)
{
  return a.id != b.id ? a.id < b.id : (a.type != b.type ? a.type < b.type : a.cls < b.cls);
}

static void must(int rc, const char *what)
{
  if (rc != MPI_SUCCESS) { fprintf(stderr, "MPI failure in %s\n", what); MPI_Abort(MPI_COMM_WORLD, 2); }
}

static uint64_t mix(uint64_t x)
{
  x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33;
  return x;
}

int main(int argc, char **argv)
{
  MPI_Init(&argc, &argv);
  MPI_Comm_set_errhandler(MPI_COMM_WORLD, MPI_ERRORS_RETURN);
  int rank, P;
  MPI_Comm_rank(MPI_COMM_WORLD, &rank);
  MPI_Comm_size(MPI_COMM_WORLD, &P);
  if (argc < 3) { if (!rank) fprintf(stderr, "usage: census_bench N points [planted]\n"); MPI_Abort(MPI_COMM_WORLD, 1); }
  int64_t N = atoll(argv[1]);
  int points = atoi(argv[2]);
  const char *plant = argc > 3 && strcmp(argv[3], "none") ? argv[3] : "";
  const char *mode = argc > 4 ? argv[4] : "sort+hash";
  int place = !strncmp(mode, "place", 5), hashing = strstr(mode, "hash") != NULL;
  /* checker slices: contiguous in the sorted inventory */
  std::vector<int64_t> lo(P + 1);
  for (int r = 0; r <= P; r++) lo[r] = N * r / P;
  /* this rank's tracers: every ID whose owner hash is this rank (the point's ownership) */
  std::vector<Rec> mine;
  for (int64_t i = 0; i < N; i++)
    if ((int) (mix((uint64_t) i) % (uint64_t) P) == rank)
      mine.push_back(Rec{i, 19, (int32_t) (i & 3)});
  if (!strcmp(plant, "dup") && rank == 0 && !mine.empty()) mine.push_back(mine[0]);
  if (!strcmp(plant, "xdup") && rank == 1 && !mine.empty()) {       /* equal counts: one replaced */
    int64_t other = -1;
    for (int64_t i = 0; i < N && other < 0; i++) if ((int) (mix((uint64_t) i) % (uint64_t) P) == 0) other = i;
    mine.back() = Rec{other, 19, (int32_t) (other & 3)};
  }
  if (!strcmp(plant, "missing") && rank == 0 && !mine.empty()) mine.pop_back();
  if (!strcmp(plant, "extra") && rank == 0) mine.push_back(Rec{N, 19, 0});
  double tc = 0, tp = 0, ta = 0, ts = 0, tv = 0, th = 0, tg = 0;
  long long sent_total = 0, scratch = 0;
  int fails = 0;
  char root_hex[65] = "";
  for (int pt = 0; pt < points; pt++) {
    double t0 = MPI_Wtime();
    std::vector<int> scount(P, 0), rcount(P, 0), sdisp(P, 0), rdisp(P, 0);
    std::vector<int> dest(mine.size());
    for (size_t k = 0; k < mine.size(); k++) {
      int64_t id = mine[k].id;
      int c = (int) (std::upper_bound(lo.begin(), lo.end(), id) - lo.begin()) - 1;
      if (c < 0) c = 0;
      if (c >= P) c = P - 1;                       /* an ID outside the inventory goes to the last slice */
      dest[k] = c;
      scount[c]++;
    }
    must(MPI_Alltoall(&scount[0], 1, MPI_INT, &rcount[0], 1, MPI_INT, MPI_COMM_WORLD), "Alltoall");
    double t1 = MPI_Wtime();
    int ns = 0, nr = 0;
    for (int r = 0; r < P; r++) { sdisp[r] = ns; ns += scount[r]; rdisp[r] = nr; nr += rcount[r]; }
    std::vector<Rec> sbuf(ns), rbuf(nr);
    std::vector<int> fill(sdisp);
    for (size_t k = 0; k < mine.size(); k++) sbuf[fill[dest[k]]++] = mine[k];
    std::vector<int> sb(P), rb(P), sd(P), rd(P);
    for (int r = 0; r < P; r++) { sb[r] = scount[r] * 16; rb[r] = rcount[r] * 16; sd[r] = sdisp[r] * 16; rd[r] = rdisp[r] * 16; }
    double t2 = MPI_Wtime();
    must(MPI_Alltoallv(&sbuf[0], &sb[0], &sd[0], MPI_BYTE, &rbuf[0], &rb[0], &rd[0], MPI_BYTE, MPI_COMM_WORLD), "Alltoallv");
    double t3 = MPI_Wtime();
    int ok = (int64_t) nr == lo[rank + 1] - lo[rank];
    std::vector<Rec> slot;
    if (!place) {
      std::sort(rbuf.begin(), rbuf.end());
    } else if (ok) {
      slot.assign(nr, Rec{-1, 0, 0});
      for (int k = 0; ok && k < nr; k++) {
        int64_t q = rbuf[k].id - lo[rank];
        if (q < 0 || q >= nr || slot[q].id >= 0) ok = 0; else slot[q] = rbuf[k];
      }
    }
    double t4 = MPI_Wtime();
    const std::vector<Rec> &v = place ? slot : rbuf;
    for (int k = 0; ok && k < nr; k++)
      if (v[k].id != lo[rank] + k || v[k].type != 19) ok = 0;
    double t5 = MPI_Wtime();
    char hex[65] = "";
    if (hashing && ok) {
      Stg04Sha256 c;
      Stg04Sha256Init(&c);
      Stg04Sha256Update(&c, &v[0], (size_t) nr * 16);
      Stg04Sha256Final(&c, hex);
    }
    double t6 = MPI_Wtime();
    std::vector<char> all(65 * P);
    must(MPI_Gather(hex, 65, MPI_CHAR, &all[0], 65, MPI_CHAR, 0, MPI_COMM_WORLD), "Gather");
    int allok = 0;
    must(MPI_Allreduce(&ok, &allok, 1, MPI_INT, MPI_MIN, MPI_COMM_WORLD), "Allreduce");
    if (rank == 0) {
      Stg04Sha256 r;
      Stg04Sha256Init(&r);
      Stg04Sha256Update(&r, &all[0], all.size());
      Stg04Sha256Final(&r, root_hex);
    }
    double t7 = MPI_Wtime();
    if (!allok) fails++;
    tc += t1 - t0; tp += t2 - t1; ta += t3 - t2; ts += t4 - t3; tv += t5 - t4; th += t6 - t5; tg += t7 - t6;
    sent_total += (long long) ns * 16;
    long long sc = (long long) (ns + nr + (place ? nr : 0)) * 16 + (long long) mine.size() * 4 + 4LL * 8 * P;
    if (sc > scratch) scratch = sc;
  }
  double loc[7] = {tc, tp, ta, ts, tv, th, tg}, mx[7];
  must(MPI_Reduce(loc, mx, 7, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD), "Reduce");
  long long sc_max = 0, sent_all = 0;
  must(MPI_Reduce(&scratch, &sc_max, 1, MPI_LONG_LONG, MPI_MAX, 0, MPI_COMM_WORLD), "Reduce");
  must(MPI_Reduce(&sent_total, &sent_all, 1, MPI_LONG_LONG, MPI_SUM, 0, MPI_COMM_WORLD), "Reduce");
  struct rusage ru;
  getrusage(RUSAGE_SELF, &ru);
  long rss = ru.ru_maxrss, rss_max = 0;
  must(MPI_Reduce(&rss, &rss_max, 1, MPI_LONG, MPI_MAX, 0, MPI_COMM_WORLD), "Reduce");
  if (rank == 0) {
    double per = 1.0 / points;
    printf("census N=%lld ranks=%d points=%d planted=%s mode=%s failed_points=%d root=%.16s\n",
           (long long) N, P, points, *plant ? plant : "none", mode, fails, root_hex);
    printf("per point, slowest rank (ms): counts %.2f pack %.2f alltoallv %.2f sort %.2f check %.2f "
           "hash %.2f gather %.2f total %.2f\n", 1e3 * mx[0] * per, 1e3 * mx[1] * per, 1e3 * mx[2] * per,
           1e3 * mx[3] * per, 1e3 * mx[4] * per, 1e3 * mx[5] * per, 1e3 * mx[6] * per,
           1e3 * per * (mx[0] + mx[1] + mx[2] + mx[3] + mx[4] + mx[5] + mx[6]));
    printf("bytes sent per point %.0f (16 per tracer: %.0f); scratch per rank %.1f MB; peak RSS %.1f MB\n",
           (double) sent_all * per, 16.0 * N, sc_max / 1e6, rss_max / 1e3);
  }
  MPI_Finalize();
  return fails ? 3 : 0;
}
