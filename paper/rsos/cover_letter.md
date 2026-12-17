<!-- Draft cover letter for Royal Society Open Science. Fill in the bracketed items before submitting. -->

17 December 2026

The Editor
Royal Society Open Science

Dear Editor,

We submit the research article **"Can deep learning beat climatology in season-ahead dengue forecasting? A ten-season rolling-origin evaluation in Brazil"** for consideration in Royal Society Open Science, in the subject area of health and disease and epidemiology.

Dengue control decisions in Brazil are taken months before transmission starts. Forecasting challenges now ask for weekly forecasts of a whole season, and deep learning models are increasingly entered in them. It is rarely shown, however, whether these models add anything to a climatology at this horizon. Our study addresses that question directly.

We evaluated a global Temporal Fusion Transformer, trained on 5,570 municipalities, and four other candidates against three climatological and persistence baselines over ten seasons, from 2015/16 to 2024/25. Each season was forecast by a model that had not seen it. The candidates were fixed in a protocol frozen before the final runs. The main findings are:

- the Transformer alone tied with a parameter climatology, and its skill varied between random seeds by more than its distance from the climatology;
- an equal-weight combination of the Transformer with two climatologies performed best, with a weighted interval score 6% below the climatology (95% CI 3–9%);
- every model, including the climatologies, underpredicted large epidemics, which accounted for about nine-tenths of the score.

We believe the paper fits the journal's emphasis on sound methods and the reporting of results regardless of their direction. The headline result is largely a negative one for the deep model on its own. We also report it with the safeguards that such a claim needs:
- a frozen protocol with dated amendments;
- seed-to-seed variability;
- a test that accounts for the selection of the best candidate;
- the forecasts of every model for the 2026/27 season, deposited on 26 November 2026 with a SHA-256 manifest, to be scored after the season ends.

All code, the protocol, the amendments and the forecasts are openly available. [Zenodo DOI]

This manuscript has not been published and is not under consideration elsewhere. [If applicable: A preprint is available at ...] All authors have approved the submission. The authors declare no competing interests.

Yours sincerely,

Zuilho Rodrigues Castro Segundo, on behalf of all authors
School of Applied Mathematics (EMAp), Fundação Getulio Vargas, Rio de Janeiro, Brazil
segundozuilho@gmail.com
