# One email or a targeted one?

A retailer sent 64,000 customers a men's email, a women's email or nothing, split at random. The men's email won. I then tested an obvious next idea, picking the right email for each customer, and **it didn't clearly beat sending the men's email to everyone.**

![The interactive page](docs/page.png)

## Built with

| | |
|---|---|
| Type of project | A/B test analysis and marketing analytics |
| Languages | Python, with HTML, CSS and JavaScript for the web page |
| Libraries | pandas, NumPy, SciPy, statsmodels, scikit-learn, Matplotlib, Jinja2 |
| Tools | JupyterLab, pytest, Ruff |
| Platform | Git, GitHub, GitHub Actions |

<table>
<tr>
<td width="42%"><a href="memo/decision_memo.pdf"><img src="memo/decision_memo.png" alt="One page decision memo"></a></td>
<td valign="top">

### Three ways to read this

**[The interactive page](docs/index.html)** lets you build your own targeting plan and see if it wins. Download it and open it in a browser.

**[The one-page memo](memo/decision_memo.pdf)** is for whoever decides what gets sent. It has the answer, the numbers behind it and what to do next.

**[The notebook](analysis.ipynb)** is for whoever checks the work. It goes from testing the split, to measuring each email, to testing the targeting rules.

### The short version

- The men's email added **$0.77** per customer in two weeks, with a range of $0.48 to $1.05.
- Nearly all of that came from more people buying. Orders weren't bigger.
- It doesn't depend on a few big orders. Counting no order above $200 cuts the gain to $0.61, with a range of $0.40 to $0.81, still clearly above zero.
- It worked even on people who had only bought women's clothing.

</td>
</tr>
</table>

## Testing a rule nobody used

Nobody was actually sent emails by a targeting rule. But since the split was random, about a third of customers happened to get what a given rule would have picked for them. Their real spend shows what the rule is worth.

![Sending rules compared](figures/sending_rules.png)

I tried a simple rule, matching past purchases, and a model that predicts spend under each email. Both land on about zero gain. Then I checked all 27 ways to give the three past-purchase groups a men's email, a women's email or nothing. None clearly beat the men's email to everyone. The ranges are wide, so a small gain could still be hiding. Finding one worth $0.10 per customer would take about 495,000 customers per group.

## The methods

| Question | Method | Code |
|---|---|---|
| Was the split fair? | Chi-square and Kruskal-Wallis tests on group sizes and traits | [`effects.py`](emailtest/effects.py) |
| What did each email change? | Regression adjusted for customer traits, robust errors, Holm correction | [`effects.py`](emailtest/effects.py) |
| More buyers or bigger orders? | Splitting the gain into the two parts | [`effects.py`](emailtest/effects.py) |
| Do a few big orders drive it? | The same regression with large orders capped | [`effects.py`](emailtest/effects.py) |
| Would targeting do better? | Cross-fitted purchase models and doubly robust estimates | [`targeting.py`](emailtest/targeting.py) |

The [tests](tests/test_effects.py) run the methods on 100 made-up experiments where I set the true answer. The 95% ranges contain it about 95% of the time.

## Run it

```bash
pip install -r requirements.txt -e ".[dev]"
jupyter lab analysis.ipynb
python -m emailtest.report   # rebuild the page and the memo, then print the memo to PDF
pytest
```

## Limits

Two weeks is short, and some sales may only have come early. The data has no profit, no unsubscribes and no copy of the emails. The test is from around 2008.

## Check the numbers

| Claim | Where it comes from |
|---|---|
| The gain from each email, and more buyers or bigger orders | [`analysis.ipynb`](analysis.ipynb), section 2 |
| Targeting rules and all 27 plans | [`analysis.ipynb`](analysis.ipynb), section 3 |
| Everything on the interactive page | [`docs/results.json`](docs/results.json) |

The code checks that the download is the same file I used. A [test](tests/test_readme.py) fails if the main numbers here stop matching the results.

## Data

The MineThatData email challenge, [shared by Kevin Hillstrom](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) in 2008. The code downloads the copy hosted for the scikit-uplift project.

## Rebuild it on your own machine

You need Python 3.12 or newer and nothing from me. [`requirements.txt`](requirements.txt) has the exact versions I used. GitHub rebuilds the results from scratch on Linux and Windows after every change, then [checks them](.github/workflows/tests.yml) against this README. The same rebuild also passed on macOS in December 2026.

The data is public. It downloads on its own, with no account, form or approval. If the link ever stops working, get the Hillstrom file elsewhere and save it as `data/hillstrom.csv.gz`.

## Can this be reused?

- **The data can't be, unless its owner agrees.** I found no license for it, so it isn't in this repo.
- **The results are about one retailer's two emails.** They don't show that men's emails, or untargeted emails, work better anywhere else.
- **The code has no license,** so please ask me before reusing it. The title font is [Fraunces](https://github.com/undercasetype/Fraunces), under the SIL Open Font License.

## Credit and citation

If you use this code or refer to this work, please credit me and link to this repo:

> Shivya Kalra (2026). *One email or a targeted one?* https://github.com/7shivya7/email-campaign-ab-test

This covers my code, charts and writing. The source data belongs to its owners and keeps their terms.
