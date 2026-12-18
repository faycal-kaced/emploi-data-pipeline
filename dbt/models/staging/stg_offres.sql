select
    source,
    offre_id,
    requete,
    payload ->> 'title' as titre,
    payload ->> 'description' as description,
    payload ->> 'redirect_url' as url,
    payload ->> 'contract_type' as type_contrat,
    payload ->> 'contract_time' as temps_travail,
    payload -> 'company' ->> 'display_name' as entreprise,
    (payload ->> 'created')::timestamptz as date_publication,
    (payload ->> 'salary_min')::numeric as salaire_min,
    charge_le
from {{ source('raw', 'offres') }}