# Documentação dos bancos

Os arquivos `.sql` desta pasta são os scripts de implantação para PostgreSQL:

1. Execute `Banco Operacional/01_banco_operacional.sql` no banco operacional.
2. Execute `DW/01_dw_schema.sql` no banco do Data Warehouse.
3. Execute `DW/02_dw_procedure.sql` no banco do Data Warehouse.

Os scripts são idempotentes e não removem tabelas nem dados. A procedure do DW usa a extensão `dblink`; a aplicação fornece a conexão ao banco operacional a partir da configuração local, sem credenciais gravadas nos SQLs.

Os arquivos XML são modelos conceituais do projeto. Para a estrutura executável e atual, use os scripts SQL. As fontes mantidas pelo projeto estão em `../database/`.
