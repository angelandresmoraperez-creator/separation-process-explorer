"""Utility prices, $/GJ of process duty, shared by every step. Looked up 2026-12-26. Operating cost only: building the boiler, cooling tower or
refrigeration plant is not included. Run this file to print the table."""
ELEC_KWH = .0916                      # $/kWh, US industrial average, October 2026 (EIA Electric Power Monthly, table 5.6.A)
GAS_MCF = [4.47, 4.42, 4.55, 5.33, 6.37, 7.20, 8.43, 5.27, 4.80, 4.19, 4.36, 4.58]   # $/Mcf, US industrial, Aug 2025 to Jul 2026 (EIA N3035US3), the latest 12 months available
GAS = sum(GAS_MCF)/12/1.036/1.05506   # $/GJ gross, 1,036 Btu/cf (EIA)
WATER = 1.0                           # $/t, large US industrial users (PNNL 2023, $3.86 per 1,000 gal in 2021)
ELEC = ELEC_KWH/3.6e-3                # $/GJ

# Steam, DOE "How to calculate the true cost of steam": fuel x (Hs - Hw) / boiler efficiency, plus 30% for water, treatment, power and upkeep
BOILER, OTHER, HW = .825, 1.30, 461.  # DOE range 80 to 85%; feedwater at 110 C (assumed), kJ/kg
def steam(hs, lat): return GAS*(hs-HW)/lat/BOILER*OTHER                                   # vapor enthalpy and latent heat, kJ/kg

# Cooling: chiller 0.541 kW/ton (FEMP, centrifugal 400 to 599 tons); a 500-ton plant splits its power 77% chiller, 8% tower fan, 7% tower pump,
# 8% chilled water pump (ASHRAE Journal, Feb 2014). 1 ton = 3.517 kW
TON, CH = 3.517, .541
FAN, PUMP, CHW = (CH*q/.77 for q in (.08, .07, .08))
TOWER_KWH = (FAN+PUMP)/(TON+CH)       # kWh of electricity per kWh sent to the tower
MAKEUP = 1.5*.01/(5.56*4.18e-3)       # t of water per GJ: 1% evaporated per 10 F of cooling, 3 cycles of concentration (DOE tip sheet)
TOWER = TOWER_KWH*ELEC+MAKEUP*WATER   # $/GJ sent to the tower
CARNOT = (TON/CH)/(279.8/(302.6-279.8))   # the chiller's share of the ideal COP at its rating point (44 F water out, 85 F water in): assumed the same when colder
def refrigerant(T): cop = CARNOT*T/(302.6-T); return ELEC/cop+(1+1/cop)*TOWER

LP, MP, HP = (round(steam(*q), 2) for q in ((2758, 2083), (2781, 2000), (2801, 1698)))
CW = round(TOWER, 2); CHILLED = round((CH+CHW)/TON*ELEC+(1+CH/TON)*TOWER, 2); R20 = round(refrigerant(253.15), 2); R50 = round(refrigerant(223.15), 2)
# Equipment. Luyben's formulas are in 2006 dollars: his compressor formula carries Marshall & Swift = 1,293 (IECR 2010, 49, 6150) and the constant
# 7,296 for exchangers follows from Douglas' formula at about 1,300, the 2006 level. The plant cost index (CEPCI) averaged 499.6 in 2006. Exact
# 2026 values are behind a paywall, so today's is built from public pieces: about 800 for 2024, 2025 up 1.6% on that, October 2026 up 9.5% on a year earlier.
CEPCI_2006, CEPCI_NOW = 499.6, 800*1.016*1.095
ESC = round(CEPCI_NOW/CEPCI_2006, 2)
SOURCES = {'steam': 'https://www1.eere.energy.gov/manufacturing/tech_assistance/pdfs/tech_brief_true_cost.pdf', 'gas': 'https://www.eia.gov/dnav/ng/hist/n3035us3m.htm',
           'power': 'https://www.eia.gov/electricity/monthly/epm_table_grapher.php?+t=epmt_5_6_a', 'chiller': 'https://www.energy.gov/eere/femp/purchasing-energy-efficient-water-cooled-electric-chillers',
           'tower': 'https://betterbuildingssolutioncenter.energy.gov/sites/default/files/resources_BP/Tipsheet%203%20-%20Increase%20Cycles%20of%20Concentration.pdf',
           'split': 'https://baltimoreaircoil.com/es/download_api_endpoint/528/ashrae_journal_feb2014_savingnrgwithct.pdf', 'water': 'https://www.osti.gov/servlets/purl/1975260',
           'base': 'https://user.eng.umd.edu/~nsw/chbe446/Luyben-syngas2MeOH.pdf', 'cepci06': 'https://issuu.com/androsov.info/docs/che_2013_04/84', 'cepci25': 'https://www.chemengonline.com/inflationary-pressures-push-2025-cepci-annual-average-higher-than-2024/', 'cepci26': 'https://www.chemengonline.com/2026-cepci-updates-october-prelim-and-september-final/'}
if __name__ == '__main__':
    print('gas %.2f $/GJ' % GAS); print(dict(LP=LP, MP=MP, HP=HP, cooling_water=CW, chilled=CHILLED, refrigerant_20=R20, refrigerant_50=R50)); print('equipment multiplier', ESC); print('tower kWh/GJ %.2f, makeup t/GJ %.3f, Carnot share %.2f' % (TOWER_KWH/3.6e-3, MAKEUP, CARNOT))
