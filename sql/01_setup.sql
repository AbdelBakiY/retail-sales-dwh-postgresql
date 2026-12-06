-- 01_setup.sql
-- (Re)création des trois schémas du data warehouse :
--   staging : données brutes importées depuis les CSV
--   dwh     : modèle en étoile (dimensions + table de faits)
--   marts   : tables d'agrégats prêtes pour l'analyse
-- ATTENTION : supprime les schémas existants et toutes leurs données.

DROP SCHEMA IF EXISTS staging CASCADE;
DROP SCHEMA IF EXISTS dwh CASCADE;
DROP SCHEMA IF EXISTS marts CASCADE;

CREATE SCHEMA staging;
CREATE SCHEMA dwh;
CREATE SCHEMA marts;
