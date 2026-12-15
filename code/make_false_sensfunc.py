import pathlib
import numpy as np
from astropy.io import fits

dir_path='magellan_fire_long_A/Science.standard'
true_sensfunc_path=pathlib.Path(dir_path)/'sensfunc.fits'

print(true_sensfunc_path.exists())

hdul=fits.open((true_sensfunc_path))
#print(hdul[1].data)

data=hdul[1].data
print(data.dtype.names)

wavelength=data['WAVE'][0]
telluric=data['TELLURIC'][0]

#print(wavelength)
print(telluric)

false_sensfunc_path=pathlib.Path(dir_path)/'new_false_sensfunc.fits'

false_telluric=np.ones_like(telluric)

# Copy the original HDU list so every HDU and its header remain unchanged
hdul_new=hdul.copy()
hdul_new[1].data['TELLURIC'][0]=false_telluric
hdul_new.writeto(false_sensfunc_path, overwrite=True)

