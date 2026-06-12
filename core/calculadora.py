"""
Calculadora de contenido PCR para bolsas flexibles.

Este módulo implementa los cálculos de:

- Volumen de estructura flexible.
- Peso de estructura flexible.
- Peso de capa PET.
- Peso total de bolsa.
- Contenido PCR (%).

Supuestos:
- PET fijo de 10 µm.
- Gramaje PET fijo de 14 g/m².
- Densidades obtenidas desde densidades_pcr.json.
"""

# =============================================================================
# Configuración
# =============================================================================

# Librerías para cálculos numéricos y manejo de datos tabulares.
import numpy as np
import pandas as pd

from pathlib import Path


# =============================================================================
# Variables globales
# =============================================================================
# Datos PET
CALIBRE_PET = 10  # µm
GRAMAJE_PET = 14  # g/m²


# Fracción másica de PCR presente en la estructura flexible.
# Ejemplo: 0.38 = 38 % PCR en la película coextruida.
PORCENTAJE_PCR = 0.38

# Ruta al archivo JSON con las densidades de la estructura PCR por calibre.
BASE_DIR = Path(__file__).parent

RUTA_DENSIDADES = BASE_DIR / "densidades_pcr.json"

# Base de datos de densidades de la estructura PCR
# utilizada para interpolación por calibre.
DF_DEN_GLOBAL = pd.read_json(RUTA_DENSIDADES, orient='records')
DF_DEN_NORMALIZED_GLOBAL = pd.json_normalize(DF_DEN_GLOBAL['datos'])
DF_DEN_PCR = (pd.concat([DF_DEN_GLOBAL['titulo'], DF_DEN_NORMALIZED_GLOBAL], 
                        axis=1
        )
        #  Ordenar para asegurar una interpolación correct
        .sort_values(by='CALIBRE [µm]')
        .reset_index(drop=True)
) 

# =============================================================================
# Funciones de cálculo
# =============================================================================

def calcular_volumen_bolsa(longitud_pelicula, longitud_fuelle, ancho_pelicula, calibre):
    """
    Calcula el volumen del material flexible de la bolsa en cm³.

    El cálculo se basa en el desarrollo plano de la estructura flexible:

        ancho_plano = 2 * longitud_pelicula + longitud_fuelle

    Se asume que:
    - El calibre total incluye una capa PET fija de 10 µm.
    - El volumen se calcula únicamente para la estructura flexible
      (calibre_total - 10 µm).

    Parameters
    ----------
    longitud_pelicula : float
        Longitud de una cara de la bolsa [mm].
    longitud_fuelle : float
        Longitud del fuelle [mm].
    ancho_pelicula : float
        Ancho de la bolsa [mm].
    calibre : float
        Calibre total de la estructura [µm].

    Returns
    -------
    float
        Volumen del material flexible [cm³].
    """
    ancho_plano_mm = 2 * longitud_pelicula + longitud_fuelle

    # Conversión de unidades
    ancho_plano_m = ancho_plano_mm / 1000
    ancho_pelicula_m = ancho_pelicula / 1000

    # Se descuenta el PET fijo de 10 µm
    calibre_m = (calibre - CALIBRE_PET) / 1e6

    volumen_m3 = ancho_plano_m * calibre_m * ancho_pelicula_m

    # Conversión de m³ a cm³
    volumen_cm3 = volumen_m3 * 1e6

    return volumen_cm3


def obtener_densidad_pcr(calibre):
    """
    Obtiene la densidad de la estructura flexible PCR para un calibre dado.

    Si el calibre existe en la base de datos se devuelve el valor exacto.
    Si el calibre se encuentra entre dos puntos experimentales se realiza
    interpolación lineal.

    La base de datos almacena únicamente el calibre flexible, por lo que
    se descuenta la capa PET fija de 10 µm antes de realizar la búsqueda.

    Parameters
    ----------
    calibre : float
        Calibre total de la estructura [µm].

    Returns
    -------
    float
        Densidad interpolada o exacta [g/cm³].

    Notes
    -----
    Retorna 0 cuando el calibre está fuera del rango disponible en la
    base de datos.
    """
    

    

    calibre_values = DF_DEN_PCR['CALIBRE [µm]'].values
    density_values = DF_DEN_PCR['Densidad [g/cm3]'].values

    # El JSON almacena únicamente el calibre flexible
    calibre_flexible = calibre - CALIBRE_PET

    # Caso 1: coincidencia exacta
    if calibre_flexible in calibre_values:
        density = (
            DF_DEN_PCR[
                DF_DEN_PCR['CALIBRE [µm]'] == calibre_flexible
            ]['Densidad [g/cm3]']
            .iloc[0]
        )
        return density

    # Caso 2: interpolación lineal
    min_calibre_df = calibre_values.min()
    max_calibre_df = calibre_values.max()

    if min_calibre_df <= calibre_flexible <= max_calibre_df:

        # Posición donde debería insertarse el calibre
        idx = np.searchsorted(calibre_values, calibre_flexible)

        lower_calibre = calibre_values[idx - 1]
        upper_calibre = calibre_values[idx]

        lower_density = density_values[idx - 1]
        upper_density = density_values[idx]

        # Protección frente a datos duplicados
        if upper_calibre == lower_calibre:
            interpolated_density = lower_density
        else:
            interpolated_density = (
                lower_density
                + (upper_density - lower_density)
                * ((calibre_flexible - lower_calibre) /
                   (upper_calibre - lower_calibre))
            )

        return interpolated_density

    print(
          f'Calibre total {calibre} µm '
          f'(flexible={calibre_flexible} µm) fuera del rango '
          f'[{min_calibre_df}, {max_calibre_df}].'
  )

    return 0


def calcular_peso_flexible(longitud_bolsa, longitud_fuelle, ancho_bolsa, calibre):
    """
    Calcula el peso de la estructura flexible PCR.

    Parameters
    ----------
    longitud_bolsa : float
        Longitud de la bolsa [mm].
    longitud_fuelle : float
        Longitud del fuelle [mm].
    ancho_bolsa : float
        Ancho de la bolsa [mm].
    calibre : float
        Calibre total de la estructura [µm].

    Returns
    -------
    float
        Peso de la estructura flexible [g].
    """
    densidad = obtener_densidad_pcr(calibre)
    volumen_bolsa = calcular_volumen_bolsa(
        longitud_bolsa,
        longitud_fuelle,
        ancho_bolsa,
        calibre
    )

    peso_flexible = volumen_bolsa * densidad

    return peso_flexible


def calcular_peso_pet(longitud_bolsa, longitud_fuelle, calibre):
    """
    Calcula el peso de la capa PET.

    Se asume un gramaje fijo de PET de 14 g/m².

    Parameters
    ----------
    longitud_bolsa : float
        Longitud de la bolsa [mm].
    longitud_fuelle : float
        Longitud del fuelle [mm].
    calibre : float
        Calibre total de la estructura [µm].

    Returns
    -------
    float
        Peso estimado de la capa PET [g].
    """
    

    ancho_plano_mm = 2 * longitud_bolsa + longitud_fuelle

    ancho_plano_m = ancho_plano_mm / 1000
    calibre_m = (calibre - CALIBRE_PET) / 1e6

    superficie_m2 = ancho_plano_m * calibre_m

    peso_pet = superficie_m2 * GRAMAJE_PET

    return peso_pet


def calcular_peso_bolsa(
    longitud_bolsa,
    longitud_fuelle,
    ancho_bolsa,
    calibre,
    aditamento=None
):
    """
    Calcula el peso total de la bolsa.

    El peso total corresponde a:

        peso PET
      + peso flexible PCR
      + peso de aditamentos

    Parameters
    ----------
    aditamento : float, optional
        Peso del aditamento (válvula, zipper, etc.) [g].

    Returns
    -------
    float
        Peso total estimado de la bolsa [g].
    """
    if aditamento is None:
        aditamento = 0

    peso_pet = calcular_peso_pet(
        longitud_bolsa,
        longitud_fuelle,
        calibre
    )

    peso_flexible = calcular_peso_flexible(
        longitud_bolsa,
        longitud_fuelle,
        ancho_bolsa,
        calibre
    )

    peso_bolsa = peso_pet + peso_flexible + aditamento

    return peso_bolsa


def calcular_pcr(
    longitud_bolsa,
    longitud_fuelle,
    ancho_bolsa,
    calibre,
    aditamento=None
):
    """
    Calcula el porcentaje de PCR presente en la bolsa terminada.

    El porcentaje se calcula como:

        %PCR = masa_flexible / masa_total_bolsa × 100

    donde la masa flexible corresponde a la estructura PCR y la masa
    total incluye PET y aditamentos.

    Parameters
    ----------
    aditamento : float, optional
        Peso del aditamento [g].

    Returns
    -------
    float
        Contenido PCR de la bolsa [%].
    """
    if aditamento is None:
        aditamento = 0

    peso_bolsa = calcular_peso_bolsa(
        longitud_bolsa,
        longitud_fuelle,
        ancho_bolsa,
        calibre,
        aditamento
    )

    peso_flexible = calcular_peso_flexible(
        longitud_bolsa,
        longitud_fuelle,
        ancho_bolsa,
        calibre
    )

    peso_pcr = peso_flexible * PORCENTAJE_PCR

    porcentaje_pcr_real = peso_pcr / peso_bolsa * 100

    return porcentaje_pcr_real

def obtener_resumen_bolsa(
    longitud_bolsa,
    longitud_fuelle,
    ancho_bolsa,
    calibre,
    aditamento=None
):
    """
    Retorna todos los resultados relevantes del cálculo.
    """

    if aditamento is None:
        aditamento = 0

    peso_flexible = calcular_peso_flexible(
        longitud_bolsa,
        longitud_fuelle,
        ancho_bolsa,
        calibre
    )

    peso_pet = calcular_peso_pet(
        longitud_bolsa,
        longitud_fuelle,
        calibre
    )

    peso_bolsa = peso_pet + peso_flexible + aditamento

    peso_pcr = peso_flexible * PORCENTAJE_PCR

    porcentaje_pcr_real = peso_pcr / peso_bolsa * 100

    return {
        "peso_bolsa": peso_bolsa,
        "peso_flexible": peso_flexible,
        "peso_pet": peso_pet,
        "peso_aditamento": aditamento,
        "peso_pcr": peso_pcr,
        "porcentaje_pcr": porcentaje_pcr_real
    }



if __name__ == "__main__":

    pct = calcular_pcr(
        longitud_bolsa=0.0,
        longitud_fuelle=0.0,
        ancho_bolsa=0.0,
        calibre=0.0,
        aditamento=None
    )

    print(f"PCR = {pct:.2f}%")