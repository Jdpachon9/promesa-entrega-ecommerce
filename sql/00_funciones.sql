-- Distancia en línea recta entre dos puntos (fórmula del haversine), en kilómetros.
CREATE OR REPLACE MACRO distancia_km(lat1, lng1, lat2, lng2) AS
    2 * 6371 * asin(sqrt(
        pow(sin(radians(lat2 - lat1) / 2), 2)
        + cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lng2 - lng1) / 2), 2)
    ));
