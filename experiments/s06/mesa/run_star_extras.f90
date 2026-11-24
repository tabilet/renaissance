! S06: S05 diagnostics plus independent energy and mixing terms in the export and an
! optional periodic burst/quiet accretion history (x_logical_ctrl(2)).
! S05 Z=0 pure H+He accreting protostar diagnostics, physical stop, stall guard,
! 16 Msun checkpoint, and normalized export helper.
module run_star_extras

   use star_lib
   use star_def
   use const_def
   use math_lib
   use chem_def, only: ih1, chem_isos

   implicit none

   integer :: snap_count = 0
   integer :: export_unit = 77
   integer :: consec_small_dt = 0
   logical :: export_open = .false.
   logical :: saved_ckpt16 = .false.
   real(dp) :: cm_msun = 0.1d0
   real(dp) :: dm_snap_low = 0.5d0
   real(dp) :: dm_snap_high = 1.0d0
   real(dp) :: ckpt_mass = 16.0d0
   real(dp) :: target_sustained_kh = 3.0d0
   real(dp) :: sustained_kh = 0d0
   real(dp) :: next_snap_mass = 0d0
   real(dp) :: prev_time_yr = 0d0
   real(dp) :: prev_mass_msun = 0d0
   real(dp) :: prev_h1_c_msun = 0d0
   ! diagnostics only: run-cumulative independent transport and energy-error terms
   real(dp) :: run_dh1_nuc = 0d0, run_dh1_mix = 0d0, run_E_err = 0d0, max_rel_E_err_L = 0d0, h1_c_first = 0d0
   real(dp) :: prev_dh1_rate = 0d0
   real(dp) :: acc_dm_msun = 0d0
   real(dp) :: acc_dh1_nuc_msun = 0d0
   real(dp) :: acc_dh1_mix_msun = 0d0
   logical :: bursty = .false.
   real(dp) :: burst_rate, quiet_rate, burst_period, burst_len
   real(dp) :: mdot_min = 1d99, mdot_max = -1d99
   real(dp) :: dh1_min = 1d99, dh1_max = -1d99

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
   end subroutine extras_controls


   subroutine extras_startup(id, restart, ierr)
      integer, intent(in) :: id
      logical, intent(in) :: restart
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return

      snap_count = 0
      run_dh1_nuc = 0d0; run_dh1_mix = 0d0; run_E_err = 0d0; max_rel_E_err_L = 0d0; h1_c_first = 0d0
      consec_small_dt = 0
      export_open = .false.
      saved_ckpt16 = .false.
      sustained_kh = 0d0
      if (s% x_ctrl(1) > 0d0) cm_msun = s% x_ctrl(1)
      if (s% x_ctrl(2) > 0d0) dm_snap_low = s% x_ctrl(2)
      if (s% x_ctrl(3) > 0d0) dm_snap_high = s% x_ctrl(3)
      if (s% x_ctrl(4) > 0d0) ckpt_mass = s% x_ctrl(4)
      if (s% x_ctrl(5) > 0d0) target_sustained_kh = s% x_ctrl(5)

      termination_code_str(t_xtra1) = 'sustained_nuclear_luminosity_contraction_halted'
      termination_code_str(t_xtra2) = 'stall_guard_small_dt'

      next_snap_mass = s% star_mass + dm_snap_low
      acc_dm_msun = 0d0
      acc_dh1_nuc_msun = 0d0
      acc_dh1_mix_msun = 0d0
      mdot_min = 1d99; mdot_max = -1d99
      dh1_min = 1d99; dh1_max = -1d99

      bursty = s% x_logical_ctrl(2)
      burst_rate = s% x_ctrl(6); quiet_rate = s% x_ctrl(7)
      burst_period = s% x_ctrl(8); burst_len = s% x_ctrl(9)
      if (bursty .and. .not. (burst_rate > 0d0 .and. quiet_rate > 0d0 .and. &
            burst_len > 0d0 .and. burst_period > burst_len)) then
         write(*, '(A)') 'S06: bad burst controls'
         ierr = -1
         return
      end if

      if (s% x_logical_ctrl(1)) then
         open(unit=export_unit, file=trim(s% log_directory) // '/s05_export.dat', &
              status='replace', action='write', iostat=ierr)
         if (ierr /= 0) return
         export_open = .true.
      end if
   end subroutine extras_startup


   integer function extras_start_step(id)
      integer, intent(in) :: id
      integer :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      extras_start_step = 0
      if (bursty) then
         ! burst first in each period; 1e-6 yr guard puts an edge into the next phase
         if (modulo(s% star_age + 1d-6, burst_period) < burst_len) then
            s% mass_change = burst_rate
         else
            s% mass_change = quiet_rate
         end if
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
      L_other = sum((s% eps_mdot(1:nz) - s% non_nuc_neu(1:nz)) * s% dm(1:nz)) / Lsun
      L_grav = L_intr - L_nuc - L_other
      L_shock_scale = (standard_cgrav * s% mstar * abs(s% mstar_dot) / s% r(1)) / Lsun
      if (s% L(1) > 0d0) then
         t_kh_yr = (standard_cgrav * s% mstar * s% mstar / (s% r(1) * s% L(1))) / secyer
      else
         t_kh_yr = 1d99
      end if
   end subroutine compute_powers


   subroutine write_snapshot_and_interval(s, h1_c_msun, dh1_rate_msun_yr)
      type (star_info), pointer :: s
      real(dp), intent(in) :: h1_c_msun, dh1_rate_msun_yr
      integer :: k, j, nz, idx_h1
      real(dp) :: L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr, mdot_yr
      real(dp) :: cm_g, m_in, m_out, r_in, r_out, r_split, frac
      real(dp) :: obs_dh1, trans_dh1
      logical :: split_cell

      if (snap_count >= 1 .and. s% star_age <= prev_time_yr) return

      nz = s% nz
      idx_h1 = s% net_iso(ih1)
      mdot_yr = (s% mstar_dot / Msun) * secyer
      call compute_powers(s, L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr)

      if (snap_count >= 1) then
         obs_dh1 = h1_c_msun - prev_h1_c_msun
         trans_dh1 = obs_dh1 - acc_dh1_nuc_msun
         write(export_unit, '(A,1X,I8,10(1X,ES25.16E3))') 'INTERVAL', snap_count, &
            prev_time_yr, s% star_age, acc_dm_msun, acc_dh1_nuc_msun, trans_dh1, &
            mdot_min, mdot_max, dh1_min, dh1_max, acc_dh1_mix_msun
      end if

      snap_count = snap_count + 1
      write(export_unit, '(A,1X,I8,1X,I8,10(1X,ES25.16E3))') 'SNAPSHOT', snap_count, s% model_number, &
         s% star_age, s% star_mass, mdot_yr, s% r(1)/Rsun, s% photosphere_r, &
         L_intr, L_grav, L_nuc, L_other, L_shock_scale
      write(export_unit, '(A,1X,I8,4(1X,ES25.16E3))') 'DIAG', snap_count, max_rel_E_err_L, run_E_err, &
         run_dh1_nuc, run_dh1_mix
      write(export_unit, '(A,1X,I6)') 'SPECIES', s% species
      do j = 1, s% species
         write(export_unit, '(A)', advance='no') ' ' // trim(chem_isos% name(s% chem_id(j)))
      end do
      write(export_unit, *)

      cm_g = cm_msun * Msun
      m_in = s% M_center
      r_in = s% R_center
      do k = nz, 1, -1
         m_out = s% m(k)
         r_out = s% r(k)
         split_cell = (m_in < cm_g .and. cm_g < m_out)
         if (split_cell) then
            frac = (cm_g - m_in) / (m_out - m_in)
            r_split = (r_in**3 + frac * (r_out**3 - r_in**3))**(1d0/3d0)
            write(export_unit, '(A,6(1X,ES25.16E3))', advance='no') 'SHELL', &
               cm_msun, r_split/Rsun, s% rho(k), s% T(k), &
               s% dxdt_nuc(idx_h1, k)*secyer, s% eps_nuc(k)
            do j = 1, s% species
               write(export_unit, '(1X,ES25.16E3)', advance='no') s% xa(j, k)
            end do
            write(export_unit, *)
         end if
         if (abs(m_out - cm_g) <= 1d-14 * cm_g) then
            write(export_unit, '(A,6(1X,ES25.16E3))', advance='no') 'SHELL', &
               cm_msun, r_out/Rsun, s% rho(k), s% T(k), &
               s% dxdt_nuc(idx_h1, k)*secyer, s% eps_nuc(k)
         else
            write(export_unit, '(A,6(1X,ES25.16E3))', advance='no') 'SHELL', &
               m_out/Msun, r_out/Rsun, s% rho(k), s% T(k), &
               s% dxdt_nuc(idx_h1, k)*secyer, s% eps_nuc(k)
         end if
         do j = 1, s% species
            write(export_unit, '(1X,ES25.16E3)', advance='no') s% xa(j, k)
         end do
         write(export_unit, *)
         m_in = m_out
         r_in = r_out
      end do
      write(export_unit, '(A)') 'END_SNAPSHOT'

      prev_time_yr = s% star_age
      prev_mass_msun = s% star_mass
      prev_h1_c_msun = h1_c_msun
      prev_dh1_rate = dh1_rate_msun_yr
      acc_dm_msun = 0d0
      acc_dh1_nuc_msun = 0d0
      acc_dh1_mix_msun = 0d0
      mdot_min = mdot_yr; mdot_max = mdot_yr
      dh1_min = dh1_rate_msun_yr; dh1_max = dh1_rate_msun_yr
   end subroutine write_snapshot_and_interval


   integer function extras_finish_step(id)
      integer, intent(in) :: id
      integer :: ierr
      type (star_info), pointer :: s
      real(dp) :: h1_c_msun, dh1_rate_msun_yr, mdot_yr, dt_yr
      real(dp) :: L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr
      real(dp) :: dm_step
      logical :: do_snap
      real(dp) :: phase_t, to_edge

      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      extras_finish_step = keep_going

      if (.not. s% x_logical_ctrl(1)) return

      call compute_central_h1(s, h1_c_msun, dh1_rate_msun_yr)
      call compute_powers(s, L_intr, L_nuc, L_grav, L_other, L_shock_scale, t_kh_yr)
      mdot_yr = (s% mstar_dot / Msun) * secyer
      dt_yr = s% dt / secyer

      if (s% model_number == 1) then
         h1_c_first = h1_c_msun
         call write_snapshot_and_interval(s, h1_c_msun, dh1_rate_msun_yr)
         next_snap_mass = s% star_mass + dm_snap_low
         return
      end if

      acc_dm_msun = acc_dm_msun + mdot_yr * dt_yr
      acc_dh1_nuc_msun = acc_dh1_nuc_msun + dh1_rate_msun_yr * dt_yr
      run_dh1_nuc = run_dh1_nuc + dh1_rate_msun_yr * dt_yr
      run_dh1_mix = run_dh1_mix + dh1_mix_rate(s) * dt_yr
      acc_dh1_mix_msun = acc_dh1_mix_msun + dh1_mix_rate(s) * dt_yr
      run_E_err = run_E_err + s% error_in_energy_conservation
      max_rel_E_err_L = max(max_rel_E_err_L, &
         abs(s% error_in_energy_conservation) / max(abs(s% L(1) * s% dt), 1d-99))
      mdot_min = min(mdot_min, mdot_yr)
      mdot_max = max(mdot_max, mdot_yr)
      dh1_min = min(dh1_min, dh1_rate_msun_yr)
      dh1_max = max(dh1_max, dh1_rate_msun_yr)

      ! Save 16 Msun checkpoint model once
      if ((.not. saved_ckpt16) .and. s% star_mass >= ckpt_mass) then
         call star_write_model(id, trim(s% log_directory) // '/checkpoint_16msun.mod', ierr)
         if (ierr == 0) then
            saved_ckpt16 = .true.
            write(*, '(A,F10.5,A,I8)') 'Saved 16 Msun checkpoint at M = ', s% star_mass, ' model = ', s% model_number
         end if
         ierr = 0
      end if

      ! Physical stop: contraction halted & nuclear share >= 90% sustained for >= target_sustained_kh * t_KH
      if (s% star_mass >= 20.0d0 .and. L_intr > 0d0 .and. &
          (L_nuc / L_intr >= 0.90d0) .and. (L_grav <= 0.15d0 * L_intr)) then
         sustained_kh = sustained_kh + dt_yr / max(t_kh_yr, 1d-12)
      else
         sustained_kh = 0d0
      end if

      if (sustained_kh >= target_sustained_kh) then
         extras_finish_step = terminate
         s% termination_code = t_xtra1
         write(*, '(A,F10.5,A,F8.3)') 'Physical stop reached at M = ', s% star_mass, ' sustained_kh = ', sustained_kh
      end if

      ! Stall guard: stop if dt < 1e-3 yr for 200 consecutive models past initial ramp
      if (s% model_number > 50) then
         if (dt_yr < 1d-3) then
            consec_small_dt = consec_small_dt + 1
         else
            consec_small_dt = 0
         end if
         if (consec_small_dt >= 200 .and. extras_finish_step /= terminate) then
            extras_finish_step = terminate
            s% termination_code = t_xtra2
            write(*, '(A,I8,A,ES12.4,A,F10.5)') 'Stall guard triggered at model ', s% model_number, &
               ' dt_yr = ', dt_yr, ' M = ', s% star_mass
         end if
      end if

      do_snap = (s% star_mass >= next_snap_mass) .or. &
                (s% star_mass >= s% star_mass_max_limit) .or. &
                (s% max_model_number > 0 .and. s% model_number >= s% max_model_number) .or. &
                (extras_finish_step == terminate)
      if (do_snap) then
         call write_snapshot_and_interval(s, h1_c_msun, dh1_rate_msun_yr)
         if (s% star_mass < 20.0d0) then
            dm_step = dm_snap_low
         else
            dm_step = dm_snap_high
         end if
         do while (next_snap_mass <= s% star_mass)
            next_snap_mass = next_snap_mass + dm_step
         end do
      end if
      if (bursty .and. extras_finish_step /= terminate) then
         phase_t = modulo(s% star_age + 1d-6, burst_period) - 1d-6
         if (phase_t < burst_len - 1d-6) then
            to_edge = burst_len - phase_t
         else
            to_edge = burst_period - phase_t
         end if
         s% dt_next = min(s% dt_next, max(to_edge, 1d-6) * secyer)
      end if
   end function extras_finish_step


   subroutine extras_after_evolve(id, ierr)
      integer, intent(in) :: id
      integer, intent(out) :: ierr
      type (star_info), pointer :: s
      ierr = 0
      call star_ptr(id, s, ierr)
      if (ierr /= 0) return
      if (.not. s% x_logical_ctrl(1)) then
         write(*, '(A,6(1X,ES16.8))') 'SEED_SUMMARY M R logTc logRhoc S_cntr_kB X_c:', &
            s% star_mass, s% r(1)/Rsun, safe_log10(s% T(s% nz)), safe_log10(s% rho(s% nz)), &
            s% entropy(s% nz), s% xa(s% net_iso(ih1), s% nz)
      end if
      if (export_open) then
         close(export_unit)
         export_open = .false.
      end if
   end subroutine extras_after_evolve


   integer function how_many_extra_history_columns(id)
      integer, intent(in) :: id
      how_many_extra_history_columns = 15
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
