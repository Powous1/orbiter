## 🛰️🛰️ Orbiter

<img src="./images/logo2.png" alt="MEME" width="400">

A desktop app (Python and Tkinter) that helps you plan your week. You describe a task, a model predicts its type and difficulty, and a scheduler fits your tasks into your free time.

## How to use it

<img src="./images/shot.png" alt="MEME" width="400">

1. **Create a task.** Enter a name, a description of at least 12 words, due date, urgency, estimated minutes and scope.
2. **Check the prediction.** Accept the predicted type and difficulty, or correct them.
3. **Plan your week.** Click **Plan my week**. Tasks that don't fit are listed at the bottom of the window.
4. **Approve.** Click **Approve plan** to save the schedule. It loads again the next time you open the app.
5. **Track progress.** Select a task in an approved plan and click **Mark selected done**.

**Skip if completion chance is below** rejects a task when the model's predicted chance of completing it is lower than this value (default 0.8).

**History (months)** and **Threshold**, above the calendar, are passed to the scheduler.

Tick **New user** if you have no history yet, so the app uses starter data.

### Sample tasks

**Add sample tasks** adds 35 examples (about 40 hours) due over the next seven days, so you can see how scheduling works. They are never saved. Click the button again to remove them.

## Data and models page

Click **Data and models** on the main screen.

- **Report:** choose how many months of history to include and a user ID (blank for everyone). You get the ratio of actual to estimated time and a set of summary tables. A ratio of 1.20 may be a default, used when there are fewer than 5 usable records.
- **Retraining:** pick a model and click **Find a new model**. Review the result, then approve or discard it.

The summary tables need at least 34 records.

## Running it

You need Python 3 with Tkinter, plus:

```bash
pip install tkcalendar pandas
```

The `backend` and `common` packages have their own dependencies, which aren't listed here.

From the project's top folder:

```bash
python -m frontend.legacy.checkpoint_legacy
```

The user profile is set at the bottom of `checkpoint_legacy.py`. Change it to your own details.

## Files

| Path | What it does |
| --- | --- |
| `frontend/legacy/checkpoint_legacy.py` | The app window |
| `frontend/legacy/tools.py` | Dialog for correcting a prediction |
| `frontend/research/translate.py` | Connects the app to the models, scheduler and task database |
| `backend/optimizer/historical/archae.py` | Loads history data and builds reports |
| `backend/`, `common/` | Models, scheduler and shared data types |
| `data/bootup_data/` | History used by the report |
| `backend/data/unfinished_tasks/` | Saved tasks (`tasks_box.db`) and schedule (`approved_plan_<user ID>.json`) |

### Report data

Files in `data/bootup_data/` can be CSV, TSV, JSON, JSONL, Parquet, Feather, Excel or SQLite. The report uses these columns:

- **Required:** `Date` (YYYY-MM-DD), `Actual_Duration_Mins`, `Est_Duration_Mins`, `Actual_Duration_Days`, `Estimated_Duration_Days`, and `Participant_ID` if filtering by user.
- **For summary tables:** `TaskType`, `Profile`, `Day_Of_Week`, `Fatigue_Level`, `Energy_Level`, `Difficulty`, `Procrastination_Mins`, `Sleep_Hours`, `Focus_Level`, `Is_Completed`.

Rows that repeat an earlier `Description` are removed.

## Known limitations

- The predicted task type always shows "Work". To fix it, change `tasktype.item` to `tasktype.item()` in `translate.py`.
- Tasks still waiting to be scheduled are lost when you close the app.
- The interface has been tested only with stand-ins for `backend` and `common`, not the real models or scheduler.
