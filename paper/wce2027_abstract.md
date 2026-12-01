**Title:** Can deep learning outperform climatology for season-ahead dengue forecasting in Brazil? A ten-season out-of-sample evaluation

**Authors' Names and Affiliations:** Zuilho Rodrigues Castro Segundo, Iasmim Ferreira de Almeida, Flávio Codeço Coelho. School of Applied Mathematics (EMAp), Fundação Getulio Vargas (FGV), Rio de Janeiro, Brazil.

**Abstract:**

**Introduction/Background:** Dengue control requires resource decisions months before transmission begins, yet it remains unclear whether deep learning improves on historical climatologies at this horizon.

**Objective:** To evaluate whether a Temporal Fusion Transformer, alone or combined with climatologies, improves season-ahead dengue forecasts in Brazil.

**Methods:** Using weekly dengue cases from 5,570 municipalities with climate and ocean covariates, we forecast each season (epidemiological week 41 to week 40) from data available at week 25, 16 to 68 weeks ahead. In a rolling-origin design covering 2015/16 to 2024/25, models were retrained for each season using only earlier data, with five random seeds. The network predicted each season's total cases and Richards-curve shape, which were converted into weekly probabilistic forecasts. We compared models against a parameter climatology across 26 federative units using the relative weighted interval score (WIS), where values below 1 favor the model. Confidence intervals came from a bootstrap of seasons.

**Results:** The Transformer alone matched climatology (relative WIS 0.995; 95% CI 0.929–1.066), beating it in 4 of 10 seasons, and its performance varied by seed (0.955–1.104). An equal-weight quantile average of the Transformer and two climatologies performed best (0.939; 95% CI 0.907–0.974), beating the reference in 8 of 10 seasons. Underprediction accounted for 90–92% of the WIS of the four main candidates in 2022/23 to 2024/25. In the 2023/24 epidemic, the combination's mean WIS was 3,582, against 403 in 2022/23 and 498 in 2024/25, and 95% interval coverage fell to 76.8%.

**Conclusions/Implications for Action:** Season-ahead dengue forecasting programs should require climatology as a benchmark and favor simple ensembles over standalone deep learning models. Because forecasts underestimated the largest epidemic, health authorities should plan surge capacity for scenarios above the forecast upper bounds. As the combination was selected on these seasons, prospective validation is needed before operational adoption.

**Keywords:** dengue; epidemic forecasting; deep learning; climatology; public health surveillance
