with offres as (
    select
        *,
        lower(titre) as titre_min
    from {{ ref('stg_offres') }}
)

select
    source,
    offre_id,
    titre,
    entreprise,
    date_publication,
    salaire_min,
    type_contrat,
    temps_travail,
    url,
    description,

    
    (titre_min ~ 'data|donn[ée]es|analytics|machine learning|business intelligence|scientist') as est_data,

    case
        when titre_min ~ 'stage|stagiaire|alternance|apprenti' then 'stage_alternance'
        when titre_min ~ 'freelance' then 'freelance'
        else 'emploi'
    end as type_poste,

    case
        when titre_min ~ 'stage|stagiaire|alternance|apprenti|junior|débutant|debutant' then 'junior'
        when titre_min ~ 'senior|sénior|lead|expert|principal|architect|manager|responsable' then 'senior'
        when titre_min ~ 'confirm|expériment|experiment' then 'confirmé'
        else 'non précisé'
    end as niveau

from offres