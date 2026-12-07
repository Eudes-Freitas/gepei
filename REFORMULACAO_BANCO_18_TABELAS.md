# Reformulação do banco GEPEI — alvo de 18 tabelas

Este documento registra o alvo adotado para a migração do schema. A versão de 18 tabelas foi escolhida para preservar integralmente os bloqueios e as evidências existentes.

## Tabelas-alvo

1. `organizacao`
2. `unidade_organizacional`
3. `usuario`
4. `grupo`
5. `perfil_usuario`
6. `plano`
7. `item_plano`
8. `plano_acao`
9. `atividade`
10. `registro_atividade`
11. `indicador`
12. `medicao_indicador`
13. `vinculo_indicador`
14. `risco`
15. `evento_risco`
16. `ciclo_relatorio`
17. `relatorio`
18. `registro_auditoria`

`notificacao` e tabelas técnicas do Django permanecem fora do domínio consolidado. Elas não serão removidas nesta etapa, porque são infraestrutura do sistema.

## Mapeamento de consolidação

| Origem | Destino | Regra |
|---|---|---|
| `Organization` | `organizacao` | preservação direta |
| `OrganizationalUnit` | `unidade_organizacional` | remove apenas a hierarquia `parent`, após validação |
| `PlanArtifact`, `StrategicAction`, `StrategicTarget`, `CriticalSuccessFactor` | `item_plano` | `tipo_item` identifica o subtipo |
| `ActionPlan` | `plano_acao` | preservação direta |
| `Activity`, `ActivityBlocker`, `ActivityEvidence` | `atividade`, `registro_atividade` | `tipo_registro` identifica bloqueio ou evidência |
| `Indicator` | `indicador` | preservação direta |
| `IndicatorMeasurement` | `medicao_indicador` | preservação direta |
| relações de indicador | `vinculo_indicador` | `tipo_vinculo` identifica a relação |
| `Risk` | `risco` | registro principal |
| avaliações, tratamentos, materializações, aceites e remediações | `evento_risco` | `tipo_evento` identifica o histórico |
| `ReportCycle` | `ciclo_relatorio` | preservação direta |
| `SectorReport`, `QuarterlySectorReport` | `relatorio` | `tipo_relatorio` identifica a origem |
| `admin.LogEntry` | `registro_auditoria` | preservação compatível |

## Regras de segurança

- Nenhuma tabela de origem será removida antes de a contagem e os vínculos serem validados.
- Os identificadores originais serão preservados sempre que possível.
- A migração será executada em fases reversíveis.
- O backup `backups/pre-schema-refactor-20261207T154722Z/` é o ponto de restauração inicial.
- CSVs de apoio serão mantidos e poderão ser reimportados.

