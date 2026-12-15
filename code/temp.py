from astroquery.simbad import Simbad
my_simbad = Simbad()
my_simbad.server = "simbad.harvard.edu"
result_table = my_simbad.query_object("HD 8745")
print(result_table)