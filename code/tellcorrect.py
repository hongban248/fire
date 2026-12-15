import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import interp1d
import matplotlib.pyplot as plt
from fire import *

LN2 = np.log(2.0)


# ------------------------------------------------------------------
# 1) 在 log-λ 空间做高斯卷积：把 telluric 谱展宽到观测分辨率
# ------------------------------------------------------------------
def smooth_telluric_to_R(wave_tell, telluric, R_obs, R_tell=None):
    """
    用高斯卷积把 telluric 透射谱展宽到观测分辨率 R_obs。

    Parameters
    ----------
    wave_tell : ndarray   telluric 波长 [micron]
    telluric  : ndarray   telluric 透射率 (1 = 透明, <1 = 吸收)
    R_obs     : float     观测光谱分辨率 λ/Δλ
    R_tell    : float|None telluric 谱自身分辨率；None 视为无限高分辨

    Returns
    -------
    tell_smooth : ndarray  与 wave_tell 同网格的展宽后透射率
    """
    logw = np.log(wave_tell)

    # 均匀化 log-λ 网格（保证卷积核像素宽度恒定）
    n = len(logw)
    dlog = (logw[-1] - logw[0]) / (n - 1)
    logw_u = logw[0] + dlog * np.arange(n)
    tell_u = np.interp(logw_u, logw, telluric)

    # 高斯 σ（以 lnλ 为单位）
    sigma_obs  = (1.0 / R_obs) / (2.0 * np.sqrt(2.0 * LN2))
    if R_tell is not None:
        sigma_tell = (1.0 / R_tell) / (2.0 * np.sqrt(2.0 * LN2))
        sigma = np.sqrt(max(sigma_obs**2 - sigma_tell**2, 0.0))
    else:
        sigma = sigma_obs

    sigma_pix = sigma / dlog
    tell_smooth_u = gaussian_filter1d(tell_u, sigma_pix, mode='nearest')

    # 插回原始波长网格
    tell_smooth = np.interp(logw, logw_u, tell_smooth_u)
    return tell_smooth


# ------------------------------------------------------------------
# 2) 主流程
# ------------------------------------------------------------------
def main():
    # ---------- 读入数据 ----------
    wave_sens, telluric = get_sensfunc_data(sensfunc_path)
    wave_sens = wave_sens / 1e4                       # Å -> micron

    wave_flux, data_flux, error_flux = read_txt("code/coadded_spectrum.txt")


    # ---------- 仪器参数 ----------
    # 由仪器/光栅/狭缝的实际值填入分辨率
    R_obs  = 100
    R_tell = None       # telluric 视为无限高分辨；若已知则填入，例如 1e5

    # ---------- 高斯卷积匹配分辨率 ----------
    telluric_conv = smooth_telluric_to_R(wave_sens, telluric,
                                         R_obs=R_obs, R_tell=R_tell)

    # ---------- 插值到观测波长网格 ----------
    f_tell = interp1d(wave_sens, telluric_conv, kind='linear',
                      bounds_error=False, fill_value=1.0)
    tell_obs = f_tell(wave_flux)

    # 防止过度矫正（饱和吸收核处 T→0 时除以极小值会炸）
    T_MIN = 0.10
    tell_obs = np.clip(tell_obs, T_MIN, 1.0)

    # ---------- 大气吸收矫正 ----------
    corrected_flux  = data_flux  / tell_obs
    corrected_error = error_flux / tell_obs

    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True,
                             gridspec_kw={'height_ratios': [2, 1]})

    axes[0].plot(wave_flux, data_flux,      'k-', lw=0.4, alpha=0.7,
                 label='original (with telluric)')
    axes[0].plot(wave_flux, corrected_flux, 'r-', lw=0.4, alpha=0.8,
                 label='corrected')
    axes[0].set_ylabel('Flux')
    axes[0].legend(loc='upper right', fontsize=9)

    axes[1].plot(wave_flux, tell_obs, 'b-', lw=0.5)
    axes[1].axhline(1.0, color='gray', ls='--', lw=0.8)
    axes[1].set_ylabel('Transmission')
    axes[1].set_xlabel('Wavelength [micron]')
    axes[1].set_ylim(0, 1.05)

    plt.tight_layout()
    #plt.savefig('telluric_correction.png', dpi=150)
    plt.show()

    return wave_flux, corrected_flux, corrected_error


if __name__ == "__main__":
    wave_flux, corrected_flux, corrected_error = main()

    def make_txt(wave, flux, error, output_path):
        with open(output_path, 'w') as f:
            f.write("# Wavelength (um)    Flux    Error\n")
            for w, fl, err in zip(wave, flux, error):
                f.write(f"{w}    {fl}    {err}\n")
    
    make_txt(wave_flux, corrected_flux, corrected_error, "code/coadded_spectrum_corrected_longsight.txt")