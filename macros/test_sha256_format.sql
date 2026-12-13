{% test sha256_format(model, column_name) %}
-- Fails for any value that is not a lowercase 64-character hex digest.
select {{ column_name }} from {{ model }}
where {{ column_name }} is null or not regexp_matches({{ column_name }}, '^[0-9a-f]{64}$')
{% endtest %}
