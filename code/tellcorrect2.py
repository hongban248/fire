import numpy as np
from scipy.interpolate import interp1d
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fire import get_sensfunc_data, read_txt, sensfunc_path


"""
使用 sensfunc 中的 TELLURIC 大气透射曲线校正合并光谱。
波长单位统一为 micron。
"""


def tellcorrection(wave_sense, telluric, wave_flux, data_flux, error_flux,
                   transmission_min=0.10):
    """将观测光谱除以插值后的大气透射系数，并传播误差。"""
    wave_sense = np.asarray(wave_sense, dtype=float).squeeze()
    telluric = np.asarray(telluric, dtype=float).squeeze()
    wave_flux = np.asarray(wave_flux, dtype=float).squeeze()
    data_flux = np.asarray(data_flux, dtype=float).squeeze()
    error_flux = np.asarray(error_flux, dtype=float).squeeze()

    if not (wave_sense.shape == telluric.shape):
        raise ValueError("wave_sense 和 telluric 的形形状必须一致")
    if not (wave_flux.shape == data_flux.shape == error_flux.shape):
        raise ValueError("wave_flux、data_flux 和 error_flux 的形状必须一致")
    if transmission_min <= 0 or transmission_min > 1:
        raise ValueError("transmission_min 必须在 (0, 1] 范围内")

    order = np.argsort(wave_sense)
    wave_sense = wave_sense[order]
    telluric = telluric[order]

    valid_sens = np.isfinite(wave_sense) & np.isfinite(telluric)
    if not np.any(valid_sens):
        raise ValueError("sensfunc 中没有有限的透射数据")

    wave_sense = wave_sense[valid_sens]
    telluric = telluric[valid_sens]
    telluric = np.clip(telluric, 0.0, 1.0)

    interpolate = interp1d(
        wave_sense,
        telluric,
        kind="linear",
        bounds_error=False,
        fill_value=(telluric[0], telluric[-1]),
    )
    transmission = interpolate(wave_flux)
    transmission = np.clip(transmission, transmission_min, 1.0)

    corrected_flux = data_flux / transmission
    corrected_error = error_flux / transmission
    return corrected_flux, corrected_error, transmission


def make_txt(wave, flux, error, output_path):
    np.savetxt(
        output_path,
        np.column_stack((wave, flux, error)),
        header="Wavelength (um)    Flux    Error",
        comments="# ",
        fmt="%.18e",
    )


def main():
    wave_sens, telluric = get_sensfunc_data(sensfunc_path)
    wave_sens = wave_sens / 1e4

    wave_flux, data_flux, error_flux = read_txt("code/coadded_spectrum.txt")
    corrected_flux, corrected_error, transmission = tellcorrection(
        wave_sens,
        telluric,
        wave_flux,
        data_flux,
        error_flux,
    )

    output_path = "code/coadded_spectrum_corrected_longsight.txt"
    figure_path = "code/figures/telluric_correction.png"
    make_txt(wave_flux, corrected_flux, corrected_error, output_path)

    fig, axes = plt.subplots(
        2, 1, figsize=(12, 8), sharex=True,
        gridspec_kw={"height_ratios": [2, 1]},
    )
    axes[0].plot(wave_flux, data_flux, "k-", lw=0.4, alpha=0.7,
                 label="original")
    axes[0].plot(wave_flux, corrected_flux, "r-", lw=0.4, alpha=0.8,
                 label="telluric corrected")
    axes[0].set_ylabel("Flux")
    axes[0].legend(loc="upper right", fontsize=9)

    axes[1].plot(wave_flux, transmission, "b-", lw=0.5)
    axes[1].axhline(1.0, color="gray", ls="--", lw=0.8)
    axes[1].set_ylabel("Transmission")
    axes[1].set_xlabel("Wavelength [micron]")
    axes[1].set_ylim(0, 1.05)

    fig.tight_layout()
    
    fig.savefig(figure_path, dpi=150)
    
    plt.close(fig)

    return wave_flux, corrected_flux, corrected_error


if __name__ == "__main__":
    wave, flux, error = main()
    print("telluric correction complete")
    print("  points:", len(wave))
    print("  corrected flux range:",
          f"{np.nanmin(flux):.6e} .. {np.nanmax(flux):.6e}")

