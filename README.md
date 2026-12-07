# Specialisation Allocation Simulator

[Open the live simulator](https://spec-allocation-simulator.streamlit.app/)

This app simulates how students could be assigned to engineering specialisations at UoA. Set the number of seats for each specialisation, then either generate example students or upload a CSV. Run the allocation and step through the results to see each decision and the seats left.

## How it works

```mermaid
flowchart TD
    A[Set specialisations and seat capacities] --> B{Choose student data}
    B -->|Generate| C[Sample GPAs and preferences]
    B -->|Upload| D[Load student CSV]
    C --> E[Sort students by GPA, highest first]
    D --> E
    E --> F[Allocate students in order]
    F --> G[Save a snapshot after each student]
    G --> H[Review assignments and remaining seats]
```

### Generating sample students

Each generated student receives an ID, a GPA, and a ranked list of distinct specialisations (`pref1`, `pref2`, ...). Preferences are selected without replacement, so a student won't list the same specialisation twice.

By default, every specialisation has an equal chance of being selected at each draw. You can optionally assign popularity weights: a higher weight makes a specialisation more likely to appear, especially earlier in preference lists.

GPAs are not drawn from a continuous curve and rounded afterward. Instead, the generator builds a discrete GPA grid and samples directly from it:

1. Seven grade points, each from 0 to 9, are averaged. This gives attainable GPA values from 0 to 9 in increments of `1/7` (64 values).
2. The selected minimum and maximum keep only grid values inside that range.
3. The normal distribution assigns a weight to each remaining GPA. Let the allowed GPA grid be $x_1, x_2, \ldots, x_m$, where $m$ is the number of grid values inside the selected minimum and maximum. For each value $x_i$, the program evaluates the normal density:

   $$w_i = \frac{1}{\sigma\sqrt{2\pi}} \exp\left(-\frac{1}{2}\left(\frac{x_i-\mu}{\sigma}\right)^2\right)$$

   Here, $\mu$ is the chosen mean, $\sigma$ is the chosen standard deviation, $\exp$ is the exponential function, and $\pi$ is pi. The mean is the centre of the curve; the standard deviation controls how quickly weights fall off on either side. A smaller standard deviation concentrates more weight near the mean, while a larger one spreads weight across more GPA values. A grid value close to the mean generally gets a larger weight than one farther away. These density values are weights—not yet probabilities—so the program normalises them across only the allowed grid values:

   $$p_i = \frac{w_i}{\sum_{j=1}^{m} w_j}, \qquad \sum_{i=1}^{m}p_i=1$$

   Thus $p_i$ is the probability of drawing GPA $x_i$, given the selected GPA range.

   **In plain language:** First, the chosen GPA range removes grid values that are out of range. The normal curve then gives each remaining GPA a relative weight, like giving each GPA a number of raffle tickets. GPAs near the mean usually get more tickets; GPAs farther away get fewer. The standard deviation controls how concentrated those tickets are around the mean. These weights are not yet the final chances: dividing each weight by the total turns them into probabilities that add up to 100%.

4. The program draws a value from this discrete distribution; it does not draw a continuous GPA and round it. Conceptually, it generates $U$ uniformly between 0 and 1, then selects the first $x_k$ whose cumulative probability reaches $U$:

   $$k = \min\left\{r : \sum_{i=1}^{r}p_i \ge U\right\}, \qquad U \sim \operatorname{Uniform}(0,1)$$

   **Worked example (illustrative numbers):** Suppose only three GPA values remain in range, and their curve weights are 1, 3, and 6. The total weight is 10, so their probabilities are 10%, 30%, and 60%. The program can picture the random draw as a point on a line from 0 to 1: the first GPA gets the interval $[0,0.1)$, the second gets $[0.1,0.4)$, and the third gets $[0.4,1]$. If the random point is 0.25, the second GPA is selected; if it is 0.72, the third is selected. The third GPA is more likely because it has a larger interval, but it is not guaranteed. In a real run, the same process uses every grid value that remains in range—not just three.
5. By default, sampling is **with replacement**: after a value is picked, it remains in the grid with the same probability for the next student, so repeats are possible. With replacement turned off, the picked value is removed and the remaining weights are renormalised before the next draw. If the requested number of students exceeds the number of grid values in range, the extra GPAs are drawn with replacement from the original grid and probabilities.

```mermaid
flowchart TD
    A[Build grid: 0 to 9 in 1/7 steps] --> B[Keep grid values within GPA minimum and maximum]
    B --> C[For each kept value, calculate its normal-curve weight]
    C --> D[Divide each weight by the sum of weights]
    D --> E[Use normalised probabilities to draw one grid value]
    E --> F{With replacement?}
    F -->|Yes| G[Keep grid and probabilities unchanged]
    F -->|No| H[Remove chosen value and renormalise remaining weights]
    G --> I{More students to generate?}
    H --> J{Any grid values left?}
    J -->|Yes| I
    J -->|No| K{More students still need GPAs?}
    K -->|Yes| L[Draw remaining GPAs with replacement from original grid]
    K -->|No| M[Return generated GPAs]
    L --> M
    I -->|Yes| E
    I -->|No| M
```

The random seed lets you reproduce generated data and random fallback assignments. It does not change the allocation priority rules.

### Allocating students

Students are processed from highest GPA to lowest. The simulator starts with `pref1`. If that specialisation has a free seat, the student is assigned there and one seat is used. If it is full, the simulator moves to `pref2`, then `pref3`, and continues through the available preference columns (up to five). It stops at the first preference with a free seat; lower-ranked preferences are not checked after an assignment.

If every listed preference is full, the optional random fallback looks for a specialisation that still has seats and is not on that student's preference list. If one exists, the simulator picks one at random and uses a seat there. If fallback is off or no eligible seats remain, the student is left unallocated (`None`). After each student, the updated capacities and assignments are saved as a snapshot before processing the next student.

```mermaid
flowchart TD
    A[Take next student in GPA order] --> B[Check preferences from pref1 onward]
    B --> C
    subgraph PreferenceLoop["Check preferences one at a time"]
        direction LR
        C[Start at pref1] --> D{Does this preference have a free seat?}
        D -->|No| F{Is there another preference?}
        F -->|Yes| G[Move to next preference: pref2, pref3, ...]
        G -->|Retry with this preference| D
    end
    D -->|Yes| E[Assign student to this preference]
    F -->|No: all preferences full| H{Random fallback enabled?}
    H -->|Yes| I{Any free seats in specs not on preference list?}
    I -->|Yes| J[Randomly choose one eligible spec]
    I -->|No| K[Leave student unallocated: None]
    H -->|No| K
    E --> L[Reduce chosen spec capacity by one]
    J --> L
    K --> M[Save snapshot without using a seat]
    L --> N[Save snapshot with updated seats and assignments]
    M --> O{More students?}
    N --> O
    O -->|Yes| A
    O -->|No| P[Show final assignments and seat counts]
```

The app records a snapshot after every student. Use the slider or navigation buttons to see who was processed, their assignment, and the remaining seats at that point. The final view also shows assignment counts and GPA ranges for specialisations that received students.

## Run the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Uploading student data

The CSV must include `id` and `gpa` columns. Add ranked preference columns named `pref1`, `pref2`, and so on. The simulator uses up to the first five preference columns.

```csv
id,gpa,pref1,pref2,pref3
1,8.5,Software,Mechanical,Civil and Environmental
2,7.9,Mechanical,Software,Electrical and Electronic
```

An example file is included as [`sample_students.csv`](sample_students.csv).

## Project files

- [`app.py`](app.py) — Streamlit interface and result visualisation.
- [`allocation.py`](allocation.py) — synthetic student generation and allocation logic.
- [`data_utils.py`](data_utils.py) — CSV loading and required-column validation.
- [`tests/`](tests) — tests for GPA sampling and allocation.

Run the tests with:

```bash
pytest -q
```
