! S08: S06's extras (experiments/s06/mesa/run_star_extras.f90, sha256 30a570788452be5c...),
! copied and extended for experiments/s08/plan.json. S06's file is not edited.
!
! Kept from S06, unchanged in meaning: the central H-1 diagnostics, compute_powers, the
! run-cumulative nuclear and mixing integrals and energy-error terms, the 15 s05_* history
! columns, and S06's physical stop (x_ctrl(5), off at 1e9 as in S06).
! Removed: the s05_export.dat snapshot export, the 16 Msun checkpoint model and the periodic
! burst history (S08 scores from LOGS/history.data alone).
! Changed: the stall guard. S06 stopped after 200 models with dt < 1e-3 yr; at M20's rates the
! mass-change limit alone sets steps below that, so a step now counts as stalled when it is
! shorter than min(1e-3 yr, 1e-3 of the mass-limited step dM/M = 10^delta_lg_star_mass_limit - 1).
! compute_powers adds the hot boundary's deposited heat to L_other, so it is counted once,
! inside L_intrinsic, and not as gravothermal power (plan boundaries.hot).
!
! Added (plan supply_scenario, boundaries, run_rules):
! - x_logical_ctrl(4): tabulated inflow from ./inflow.dat (experiments/s08/inputs/<role>.dat):
!   Mdot piecewise constant between rows, set each step through s% mass_change; dt_next is
!   cut so that every step ends on or before the next row edge.
! - x_logical_ctrl(5): hot boundary, G M Mdot / R deposited uniformly per unit mass in the
!   outer 1% of the mass through other_energy (needs use_other_energy = .true.).
! - x_logical_ctrl(6): follow-through stop when all nine S02 sensitivity pairs have confirmed
!   a sustained episode, by S02's rule applied to each accepted model (a stop trigger only;
!   verdicts are scored offline from the retained history rows).
! - stops, first met in model order; within one step: stall (not computed), the cumulative wall
!   clock (x_ctrl(10) hours, kept across restarts), the history's last row, follow-through.
! - LOGS/s08_state.dat: one line of run state per accepted model, read back on a restart from
!   a photo, so the retained branch continues from its own state; the wall clock continues
!   from the last line written. LOGS/s08_stop.txt: one line per attempt with its stop.
! - ten s08_* history columns.
module run_star_extras

   use star_lib
   use star_def
   use const_def
   use math_lib
   use auto_diff
   use chem_def, only: ih1

   implicit none

   integer, parameter :: n_share = 3, n_time = 3, n_pair = 9, n_state = 28
   real(dp), parameter :: shares(n_share) = [0.5d0, 0.8d0, 0.9d0]
   real(dp), parameter :: times(n_time) = [0.5d0, 1.0d0, 2.0d0]
   real(dp), parameter :: gamma_min = 1d0, fuel_min = 1d-3, central_msun = 0.1d0
   ! S02 plan constants: Lsun per (Msun/yr) of H-1 destroyed, as classify.py computes it
   real(dp), parameter :: q_lsun = 6d18 * 1.98847d33 / 31557600d0 / 3.828d33
   real(dp), parameter :: heated_fraction = 0.01d0
   real(dp), parameter :: ten_au_cm = 10d0 * 1.495978707d13

   integer :: consec_small_dt = 0
   real(dp) :: cm_msun = 0.1d0
   real(dp) :: target_sustained_kh = 3.0d0
   real(dp) :: sustained_kh = 0d0
   real(dp) :: run_dh1_nuc = 0d0, run_dh1_mix = 0d0, run_E_err = 0d0, max_rel_E_err_L = 0d0, h1_c_first = 0d0

   logical :: diag_on = .false., table_on = .false., hot_on = .false., follow_on = .false.
   integer :: ntab = 0
   real(dp), allocatable :: tab_t(:), tab_g(:)
   real(dp) :: m_seed = 0d0
   real(dp) :: wall_base = 0d0, wall_now = 0d0, wall_limit_s = 72d0 * 3600d0
   integer(8) :: clock0 = 0, clock_rate = 1
   real(dp) :: last_L_acc = 0d0

   ! online S02 state
   logical :: have_h0 = .false.
   real(dp) :: on_h0 = 0d0, prev_age = 0d0, prev_tkh = 1d99
   logical :: in_ep(n_share) = .false.
   real(dp) :: tau(n_share) = 0d0
   logical :: conf(n_pair) = .false.

   integer :: state_unit = 0
   logical :: state_open = .false.   ! newunit numbers are negative, so the unit's sign says nothing
   character(len=64) :: stop_reason = ''

contains

   subroutine extras_controls(id, ierr)
      integer, intent(in) :: id
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return

      s% extras_startup => extras_startup
      s% extras_start_step => extras_start_step
      s% extras_check_model => extras_check_model
      s% extras_finish_step => extras_finish_step
      s% extras_after_evolve => extras_after_evolve
      s% how_many_extra_history_columns => how_many_extra_history_columns
      s% data_for_extra_history_columns => data_for_extra_history_columns
      s% how_many_extra_profile_columns => how_many_extra_profile_columns
      s% data_for_extra_profile_columns => data_for_extra_profile_columns
      s% how_many_extra_history_header_items => how_many_extra_history_header_items
      s% data_for_extra_history_header_items => data_for_extra_history_header_items
      s% how_many_extra_profile_header_items => how_many_extra_profile_header_items
      s% data_for_extra_profile_header_items => data_for_extra_profile_header_items
      s% other_energy => s08_other_energy
   end subroutine extras_controls


   subroutine extras_startup(id, restart, ierr)
      integer, intent(in) :: id
      logical, intent(in) :: restart
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return

      run_dh1_nuc = 0d0; run_dh1_mix = 0d0; run_E_err = 0d0; max_rel_E_err_L = 0d0; h1_c_first = 0d0
      consec_small_dt = 0
      sustained_kh = 0d0
      have_h0 = .false.; on_h0 = 0d0; prev_age = 0d0; prev_tkh = 1d99
      in_ep = .false.; tau = 0d0; conf = .false.
      last_L_acc = 0d0
      stop_reason = ''
      if (s% x_ctrl(1) > 0d0) cm_msun = s% x_ctrl(1)
      if (s% x_ctrl(5) > 0d0) target_sustained_kh = s% x_ctrl(5)
      if (s% x_ctrl(10) > 0d0) wall_limit_s = s% x_ctrl(10) * 3600d0

      termination_code_str(t_xtra1) = 'sustained_nuclear_luminosity_contraction_halted'
      termination_code_str(t_xtra2) = 'stall_guard_small_dt'

      diag_on = s% x_logical_ctrl(1)
      table_on = s% x_logical_ctrl(4)
      hot_on = s% x_logical_ctrl(5)
      follow_on = s% x_logical_ctrl(6)
      if (.not. diag_on) return

      if (hot_on .and. .not. s% use_other_energy) then
         write(*, '(A)') 'S08: hot boundary needs use_other_energy = .true.'
         ierr = -1
         return
      end if
      if (table_on) then
         call read_table(ierr)
         if (ierr /= 0) return
      end if

      call system_clock(clock0, clock_rate)
      if (restart) then
         call restore_state(s, ierr)
         if (ierr /= 0) return
         open(newunit=state_unit, file=trim(s% log_directory) // '/s08_state.dat', &
              status='old', position='append', action='write', iostat=ierr)
      else
         m_seed = s% star_mass
         wall_base = 0d0
         open(newunit=state_unit, file=trim(s% log_directory) // '/s08_state.dat', &
              status='replace', action='write', iostat=ierr)
      end if
      state_open = (ierr == 0)
      if (.not. state_open) write(*, '(A)') 'S08: cannot open LOGS/s08_state.dat'
      wall_now = wall_base
   end subroutine extras_startup


   subroutine read_table(ierr)
      integer, intent(out) :: ierr
      integer :: u, i, n_read
      character(len=256) :: line
      ierr = 0
      open(newunit=u, file='inflow.dat', status='old', action='read', iostat=ierr)
      if (ierr /= 0) then
         write(*, '(A)') 'S08: cannot open inflow.dat'
         return
      end if
      n_read = -1
      i = 0
      do
         read(u, '(A)', iostat=ierr) line
         if (ierr /= 0) exit
         line = adjustl(line)
         if (len_trim(line) == 0 .or. line(1:1) == '#') cycle
         if (n_read < 0) then
            read(line, *) n_read
            if (allocated(tab_t)) deallocate(tab_t, tab_g)
            allocate(tab_t(n_read), tab_g(n_read))
         else
            i = i + 1
            if (i > n_read) exit
            read(line, *) tab_t(i), tab_g(i)
         end if
      end do
      close(u)
      ierr = 0
      ntab = n_read
      if (n_read < 2 .or. i /= n_read) then
         write(*, '(A,2I8)') 'S08: inflow.dat row count mismatch ', n_read, i
         ierr = -1
         return
      end if
      if (tab_t(1) /= 0d0 .or. tab_g(1) /= 0d0) then
         write(*, '(A)') 'S08: inflow.dat must start at t = 0, gain = 0'
         ierr = -1
         return
      end if
      do i = 2, ntab
         if (.not. (tab_t(i) > tab_t(i-1) .and. tab_g(i) >= tab_g(i-1))) then
            write(*, '(A,I8)') 'S08: inflow.dat not increasing at row ', i
            ierr = -1
            return
         end if
      end do
      write(*, '(A,I8,A,ES16.8,A,ES16.8)') 'S08: inflow table rows ', ntab, ' end_yr ', tab_t(ntab), &
         ' gain_msun ', tab_g(ntab)
   end subroutine read_table


   real(dp) function edge_eps(t)
      real(dp), intent(in) :: t
      edge_eps = 1d-12 * max(t, 1d0)
   end function edge_eps


   integer function interval_at(t)
      ! i with tab_t(i) <= t < tab_t(i+1) (an edge within edge_eps counts as reached);
      ! ntab once t has reached the last row
      real(dp), intent(in) :: t
      integer :: i
      interval_at = ntab
      do i = 1, ntab - 1
         if (t < tab_t(i+1) - edge_eps(tab_t(i+1))) then
            interval_at = i
            return
         end if
      end do
   end function interval_at


   real(dp) function table_rate(i)
      integer, intent(in) :: i
      if (i < 1 .or. i >= ntab) then
         table_rate = 0d0
      else
         table_rate = (tab_g(i+1) - tab_g(i)) / (tab_t(i+1) - tab_t(i))
      end if
   end function table_rate


   real(dp) function table_target(t)
      real(dp), intent(in) :: t
      integer :: i
      i = interval_at(t)
      if (i >= ntab) then
         table_target = tab_g(ntab)
      else
         table_target = tab_g(i) + table_rate(i) * max(t - tab_t(i), 0d0)
      end if
   end function table_target


   subroutine cut_to_edge(s)
      ! end the next step on the next row edge; split a near-edge remainder into two steps
      type (star_info), pointer :: s
      integer :: i
      real(dp) :: to_edge
      i = interval_at(s% star_age)
      if (i < 1 .or. i >= ntab) return
      to_edge = (tab_t(i+1) - s% star_age) * secyer
      if (to_edge <= s% dt_next) then
         s% dt_next = to_edge
      else if (to_edge < 2d0 * s% dt_next) then
         s% dt_next = 0.5d0 * to_edge
      end if
   end subroutine cut_to_edge


   integer function extras_start_step(id)
      integer, intent(in) :: id
      integer :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      extras_start_step = 0
      if (diag_on .and. table_on) then
         s% mass_change = table_rate(interval_at(s% star_age))
         call cut_to_edge(s)
      end if
   end function extras_start_step


   integer function extras_check_model(id)
      integer, intent(in) :: id
      integer :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      extras_check_model = keep_going
   end function extras_check_model


   subroutine s08_other_energy(id, ierr)
      ! hot boundary: L_acc = G M Mdot / R, uniform per gram over m >= (1 - heated_fraction) M
      integer, intent(in) :: id
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      integer :: k
      real(dp) :: L_acc, cut, per_gram
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      do k = 1, s% nz
         s% extra_heat(k) = 0d0
      end do
      last_L_acc = 0d0
      if (.not. hot_on) return
      if (s% mstar_dot <= 0d0) return
      L_acc = standard_cgrav * s% mstar * s% mstar_dot / s% r(1)
      cut = (1d0 - heated_fraction) * s% mstar
      per_gram = L_acc / (heated_fraction * s% mstar)
      do k = 1, s% nz
         if (s% m(k) <= cut) exit
         if (s% m(k) - s% dm(k) >= cut) then
            s% extra_heat(k) = per_gram                               ! wholly inside the layer
         else
            s% extra_heat(k) = per_gram * (s% m(k) - cut) / s% dm(k)  ! straddles the cut
         end if
      end do
      last_L_acc = L_acc / Lsun
   end subroutine s08_other_energy


   real(dp) function heat_lsun(s)
      ! mass integral of the deposited heat, Lsun (0 on the cold boundary)
      type (star_info), pointer :: s
      integer :: k
      heat_lsun = 0d0
      if (.not. hot_on) return
      do k = 1, s% nz
         heat_lsun = heat_lsun + s% extra_heat(k)% val * s% dm(k)
      end do
      heat_lsun = heat_lsun / Lsun
   end function heat_lsun


   subroutine compute_central_h1(s, h1_c_msun, dh1_rate_msun_yr)
      type (star_info), pointer :: s
      real(dp), intent(out) :: h1_c_msun, dh1_rate_msun_yr
      integer :: k, idx_h1
      real(dp) :: cm_g, m_in, m_out, dm_in

      idx_h1 = s% net_iso(ih1)
      cm_g = cm_msun * Msun
      h1_c_msun = 0d0
      dh1_rate_msun_yr = 0d0
      m_in = s% M_center
      do k = s% nz, 1, -1
         m_out = s% m(k)
         if (m_in >= cm_g) exit
         dm_in = min(m_out, cm_g) - m_in
         if (dm_in > 0d0) then
            h1_c_msun = h1_c_msun + dm_in * s% xa(idx_h1, k)
            dh1_rate_msun_yr = dh1_rate_msun_yr + dm_in * s% dxdt_nuc(idx_h1, k)
         end if
         m_in = m_out
      end do
      h1_c_msun = h1_c_msun / Msun
      dh1_rate_msun_yr = (dh1_rate_msun_yr / Msun) * secyer
   end subroutine compute_central_h1


   real(dp) function dh1_mix_rate(s)
      ! MESA's own mixing source term (independent of the observed-minus-nuclear transport)
      type (star_info), pointer :: s
      integer :: k, idx
      real(dp) :: m_in, m_out, dm_in
      idx = s% net_iso(ih1)
      dh1_mix_rate = 0d0
      m_in = s% M_center
      do k = s% nz, 1, -1
         m_out = s% m(k)
         if (m_in >= cm_msun * Msun) exit
         dm_in = min(m_out, cm_msun * Msun) - m_in
         if (dm_in > 0d0) dh1_mix_rate = dh1_mix_rate + dm_in * s% dxdt_mix(idx, k)
         m_in = m_out
      end do
      dh1_mix_rate = (dh1_mix_rate / Msun) * secyer
   end function dh1_mix_rate


   subroutine compute_powers(s, L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr)
      type (star_info), pointer :: s
      real(dp), intent(out) :: L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr
      integer :: nz
      nz = s% nz
      L_intr = s% L(1) / Lsun
      L_nuc = sum(s% eps_nuc(1:nz) * s% dm(1:nz)) / Lsun
      L_other = sum((s% eps_mdot(1:nz) - s% non_nuc_neu(1:nz)) * s% dm(1:nz)) / Lsun + heat_lsun(s)
      L_grav = L_intr - L_nuc - L_other
      L_shock_scale = (standard_cgrav * s% mstar * abs(s% mstar_dot) / s% r(1)) / Lsun
      if (s% L(1) > 0d0) then
         t_kh_yr = (standard_cgrav * s% mstar * s% mstar / (s% r(1) * s% L(1))) / secyer
      else
         t_kh_yr = 1d99
      end if
   end subroutine compute_powers


   subroutine online_s02(s, L_intr, t_kh_yr, h1_c_msun, dh1_rate_msun_yr)
      ! S02's rule on this accepted model for all nine pairs (online.py mirrors it)
      type (star_info), pointer :: s
      real(dp), intent(in) :: L_intr, t_kh_yr, h1_c_msun, dh1_rate_msun_yr
      real(dp) :: lh, pc, gam, share, fuel
      integer :: i, j
      if (.not. have_h0) then
         on_h0 = h1_c_msun
         have_h0 = .true.
      end if
      lh = max(1d-99, s% power_h_burn)          ! 10**log_LH, log_LH = safe_log10(power_h_burn)
      pc = max(0d0, -dh1_rate_msun_yr) * q_lsun
      gam = (pc / central_msun) / (lh / s% star_mass)
      if (L_intr /= 0d0) then
         share = lh / L_intr
      else
         share = -1d0
      end if
      fuel = (on_h0 - h1_c_msun) / on_h0
      do i = 1, n_share
         if (share >= shares(i) .and. gam >= gamma_min) then
            if (in_ep(i)) then
               tau(i) = tau(i) + 0.5d0 * (s% star_age - prev_age) * (1d0/prev_tkh + 1d0/t_kh_yr)
            else
               in_ep(i) = .true.
               tau(i) = 0d0
            end if
            do j = 1, n_time
               if (tau(i) >= times(j) .and. fuel >= fuel_min) conf((i-1)*n_time + j) = .true.
            end do
         else
            in_ep(i) = .false.
            tau(i) = 0d0
         end if
      end do
      prev_age = s% star_age
      prev_tkh = t_kh_yr
   end subroutine online_s02


   real(dp) function pair_mask()
      integer :: i
      pair_mask = 0d0
      do i = 1, n_pair
         if (conf(i)) pair_mask = pair_mask + 2d0**(i-1)
      end do
   end function pair_mask


   real(dp) function b2r(b)
      logical, intent(in) :: b
      b2r = 0d0
      if (b) b2r = 1d0
   end function b2r


   subroutine save_state(s)
      type (star_info), pointer :: s
      real(dp) :: v(n_state)
      integer :: i
      if (.not. state_open) return
      v(1) = wall_now; v(2) = m_seed; v(3) = h1_c_first; v(4) = run_dh1_nuc; v(5) = run_dh1_mix
      v(6) = run_E_err; v(7) = max_rel_E_err_L; v(8) = dble(consec_small_dt); v(9) = sustained_kh
      v(10) = b2r(have_h0); v(11) = on_h0; v(12) = prev_age; v(13) = prev_tkh
      do i = 1, n_share
         v(13+i) = b2r(in_ep(i))
         v(16+i) = tau(i)
      end do
      do i = 1, n_pair
         v(19+i) = b2r(conf(i))
      end do
      write(state_unit, '(I10,28(1X,ES25.16E3))') s% model_number, v
      flush(state_unit)
   end subroutine save_state


   subroutine restore_state(s, ierr)
      ! the latest line for the restart model is the retained branch's state there;
      ! the wall clock continues from the last line written, abandoned work included
      type (star_info), pointer :: s
      integer, intent(out) :: ierr
      integer :: u, m, i
      real(dp) :: v(n_state), keep(n_state)
      logical :: found
      ierr = 0
      found = .false.
      wall_base = 0d0
      open(newunit=u, file=trim(s% log_directory) // '/s08_state.dat', status='old', action='read', iostat=ierr)
      if (ierr /= 0) then
         write(*, '(A)') 'S08: restart without LOGS/s08_state.dat'
         return
      end if
      do
         read(u, *, iostat=ierr) m, v
         if (ierr /= 0) exit
         wall_base = v(1)
         if (m == s% model_number) then
            keep = v
            found = .true.
         end if
      end do
      close(u)
      ierr = 0
      if (.not. found) then
         write(*, '(A,I10)') 'S08: no saved state for restart model ', s% model_number
         ierr = -1
         return
      end if
      m_seed = keep(2); h1_c_first = keep(3); run_dh1_nuc = keep(4); run_dh1_mix = keep(5)
      run_E_err = keep(6); max_rel_E_err_L = keep(7); consec_small_dt = nint(keep(8)); sustained_kh = keep(9)
      have_h0 = keep(10) > 0.5d0; on_h0 = keep(11); prev_age = keep(12); prev_tkh = keep(13)
      do i = 1, n_share
         in_ep(i) = keep(13+i) > 0.5d0
         tau(i) = keep(16+i)
      end do
      do i = 1, n_pair
         conf(i) = keep(19+i) > 0.5d0
      end do
      write(*, '(A,I10,A,F12.1)') 'S08: restored state at model ', s% model_number, ' wall_s ', wall_base
   end subroutine restore_state


   subroutine request_stop(s, reason, code)
      type (star_info), pointer :: s
      character(len=*), intent(in) :: reason
      integer, intent(inout) :: code
      if (code == terminate) return
      code = terminate
      stop_reason = reason
      termination_code_str(t_xtra1) = reason
      s% termination_code = t_xtra1
      write(*, '(A,A,A,I10,A,F14.6,A,ES16.8)') 'S08 stop: ', trim(reason), ' model ', s% model_number, &
         ' M = ', s% star_mass, ' age_yr = ', s% star_age
   end subroutine request_stop


   integer function extras_finish_step(id)
      integer, intent(in) :: id
      integer :: ierr
      type (star_info), pointer :: s
      real(dp) :: h1_c_msun, dh1_rate_msun_yr, mdot_yr, dt_yr
      real(dp) :: L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr
      real(dp) :: dm_ref_yr, stall_dt_yr
      integer(8) :: clock_now

      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      extras_finish_step = keep_going

      if (.not. diag_on) return

      call compute_central_h1(s, h1_c_msun, dh1_rate_msun_yr)
      call compute_powers(s, L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr)
      mdot_yr = (s% mstar_dot / Msun) * secyer
      dt_yr = s% dt / secyer

      if (s% model_number == 1) then
         h1_c_first = h1_c_msun
      else
         run_dh1_nuc = run_dh1_nuc + dh1_rate_msun_yr * dt_yr
         run_dh1_mix = run_dh1_mix + dh1_mix_rate(s) * dt_yr
         run_E_err = run_E_err + s% error_in_energy_conservation
         max_rel_E_err_L = max(max_rel_E_err_L, &
            abs(s% error_in_energy_conservation) / max(abs(s% L(1) * s% dt), 1d-99))
      end if

      call online_s02(s, L_intr, t_kh_yr, h1_c_msun, dh1_rate_msun_yr)

      ! S06's physical stop (off at x_ctrl(5) = 1e9)
      if (s% star_mass >= 20.0d0 .and. L_intr > 0d0 .and. &
          (L_nuc / L_intr >= 0.90d0) .and. (L_grav <= 0.15d0 * L_intr)) then
         sustained_kh = sustained_kh + dt_yr / max(t_kh_yr, 1d-12)
      else
         sustained_kh = 0d0
      end if

      ! stall guard (see header)
      if (s% model_number > 50) then
         stall_dt_yr = 1d-3
         if (abs(mdot_yr) > 0d0) then
            dm_ref_yr = (exp10(s% delta_lg_star_mass_limit) - 1d0) * s% star_mass / abs(mdot_yr)
            stall_dt_yr = min(stall_dt_yr, 1d-3 * dm_ref_yr)
         end if
         if (dt_yr < stall_dt_yr) then
            consec_small_dt = consec_small_dt + 1
         else
            consec_small_dt = 0
         end if
      end if

      call system_clock(clock_now)
      wall_now = wall_base + dble(clock_now - clock0) / dble(clock_rate)

      if (consec_small_dt >= 200) call request_stop(s, 'not_computed_stall_guard', extras_finish_step)
      if (wall_now >= wall_limit_s) call request_stop(s, 'wall_clock', extras_finish_step)
      if (table_on) then
         if (interval_at(s% star_age) >= ntab) call request_stop(s, 'history_end', extras_finish_step)
      end if
      if (follow_on .and. all(conf)) call request_stop(s, 'follow_through_nine_pairs', extras_finish_step)
      if (sustained_kh >= target_sustained_kh) call request_stop(s, 's06_physical_stop', extras_finish_step)

      call save_state(s)
      if (table_on .and. extras_finish_step /= terminate) call cut_to_edge(s)
   end function extras_finish_step


   subroutine extras_after_evolve(id, ierr)
      integer, intent(in) :: id
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      integer :: u
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      if (.not. diag_on) then
         write(*, '(A,6(1X,ES16.8))') 'SEED_SUMMARY M R logTc logRhoc S_cntr_kB X_c:', &
            s% star_mass, s% r(1)/Rsun, safe_log10(s% T(s% nz)), safe_log10(s% rho(s% nz)), &
            s% entropy(s% nz), s% xa(s% net_iso(ih1), s% nz)
         return
      end if
      if (state_open) then
         close(state_unit)
         state_open = .false.
      end if
      if (len_trim(stop_reason) == 0) stop_reason = 'mesa'
      open(newunit=u, file=trim(s% log_directory) // '/s08_stop.txt', position='append', action='write', iostat=ierr)
      if (ierr == 0) then
         write(u, '(A,1X,I6,1X,I6,1X,I10,3(1X,ES25.16E3))') trim(stop_reason), s% termination_code, &
            s% result_reason, s% model_number, s% star_age, s% star_mass, wall_now
         close(u)
      end if
      ierr = 0
   end subroutine extras_after_evolve


   integer function how_many_extra_history_columns(id)
      integer, intent(in) :: id
      how_many_extra_history_columns = 25
   end function how_many_extra_history_columns


   subroutine data_for_extra_history_columns(id, n, names, vals, ierr)
      integer, intent(in) :: id, n
      character (len=maxlen_history_column_name) :: names(n)
      real(dp) :: vals(n)
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      real(dp) :: h1_c_msun, dh1_rate_msun_yr, L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr

      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return

      call compute_central_h1(s, h1_c_msun, dh1_rate_msun_yr)
      call compute_powers(s, L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr)

      names(1) = 's05_h1_central_msun'
      vals(1) = h1_c_msun
      names(2) = 's05_dh1_nuc_rate_msun_yr'
      vals(2) = dh1_rate_msun_yr
      names(3) = 's05_L_intrinsic_lsun'
      vals(3) = L_intr
      names(4) = 's05_L_nuclear_net_lsun'
      vals(4) = L_nuc
      names(5) = 's05_L_gravothermal_lsun'
      vals(5) = L_grav
      names(6) = 's05_L_other_internal_lsun'
      vals(6) = L_other
      names(7) = 's05_L_shock_scale_lsun'
      vals(7) = L_shock_scale
      names(8) = 's05_t_kh_yr'
      vals(8) = t_kh_yr
      names(9) = 's05_sustained_kh'
      vals(9) = sustained_kh
      names(10) = 's05_run_dh1_nuc_msun'
      vals(10) = run_dh1_nuc
      names(11) = 's05_run_dh1_mix_msun'
      vals(11) = run_dh1_mix
      names(12) = 's05_h1_central_first_msun'
      vals(12) = h1_c_first
      names(13) = 's05_run_E_err_erg'
      vals(13) = run_E_err
      names(14) = 's05_max_rel_E_err_Ldt'
      vals(14) = max_rel_E_err_L
      names(15) = 's05_R_core'   ! outer hydrostatic model radius r(1), not the photosphere
      vals(15) = s% r(1)/Rsun
      names(16) = 's08_delivered_msun'
      vals(16) = s% star_mass - m_seed
      names(17) = 's08_target_msun'
      vals(17) = 0d0
      if (table_on) vals(17) = table_target(s% star_age)
      names(18) = 's08_mass_change_msun_yr'
      vals(18) = s% mass_change
      names(19) = 's08_L_acc_used_lsun'
      vals(19) = last_L_acc
      names(20) = 's08_L_heat_lsun'
      vals(20) = heat_lsun(s)
      names(21) = 's08_R_over_10AU'
      vals(21) = s% r(1) / ten_au_cm
      names(22) = 's08_wall_s'
      vals(22) = wall_now
      names(23) = 's08_pairs_confirmed'
      vals(23) = dble(count(conf))
      names(24) = 's08_pairs_mask'
      vals(24) = pair_mask()
      names(25) = 's08_interval'
      vals(25) = 0d0
      if (table_on) vals(25) = dble(interval_at(s% star_age))
   end subroutine data_for_extra_history_columns


   integer function how_many_extra_profile_columns(id)
      integer, intent(in) :: id
      how_many_extra_profile_columns = 0
   end function how_many_extra_profile_columns


   subroutine data_for_extra_profile_columns(id, n, nz, names, vals, ierr)
      integer, intent(in) :: id, n, nz
      character (len=maxlen_profile_column_name) :: names(n)
      real(dp) :: vals(nz,n)
      integer, intent(out) :: ierr
      ierr = 0
   end subroutine data_for_extra_profile_columns


   integer function how_many_extra_history_header_items(id)
      integer, intent(in) :: id
      how_many_extra_history_header_items = 0
   end function how_many_extra_history_header_items


   subroutine data_for_extra_history_header_items(id, n, names, vals, ierr)
      integer, intent(in) :: id, n
      character (len=maxlen_history_column_name) :: names(n)
      real(dp) :: vals(n)
      integer, intent(out) :: ierr
      ierr = 0
   end subroutine data_for_extra_history_header_items


   integer function how_many_extra_profile_header_items(id)
      integer, intent(in) :: id
      how_many_extra_profile_header_items = 0
   end function how_many_extra_profile_header_items


   subroutine data_for_extra_profile_header_items(id, n, names, vals, ierr)
      integer, intent(in) :: id, n
      character (len=maxlen_profile_column_name) :: names(n)
      real(dp) :: vals(n)
      integer, intent(out) :: ierr
      ierr = 0
   end subroutine data_for_extra_profile_header_items

end module run_star_extras
