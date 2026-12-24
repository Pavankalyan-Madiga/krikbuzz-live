import { useCallback, useEffect, useState } from "react";

import {
  Target,
  Trophy,
  Activity,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
  RefreshCw,
  Users
} from "lucide-react";

import predictionService from "../services/predictionService";
import AppLoader from "../../../components/AppLoader";

const DEMO_MATCH_ID = "e3b2d332-29fc-437e-9d5e-dd8b2ce9b674";

function PredictionsPage() {
  const [matches, setMatches] = useState([]);
  const [inningsList, setInningsList] = useState([]);

  const [selectedMatch, setSelectedMatch] = useState(null);
  const [selectedInnings, setSelectedInnings] = useState(null);

  const [predictedRuns, setPredictedRuns] = useState(40);
  const [predictedWickets, setPredictedWickets] = useState(1);

  const [myPredictions, setMyPredictions] = useState([]);
  const [allPredictions, setAllPredictions] = useState([]);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [message, setMessage] = useState(null);

  const getCurrentOver = (legalBalls) => {
    const completedOvers = Math.floor(legalBalls / 6);
    const remainingBalls = legalBalls % 6;

    return completedOvers + (remainingBalls > 0 ? 1 : 0);
  };

  const loadMatchPredictions = useCallback(async (matchId) => {
    if (!matchId) {
      setMyPredictions([]);
      setAllPredictions([]);
      return;
    }

    try {
      const [myData, allData] = await Promise.all([
        predictionService.getMyPredictions(matchId),
        predictionService.getMatchPredictions(matchId)
      ]);

      setMyPredictions(myData);
      setAllPredictions(allData);
    } catch (error) {
      console.error("Failed to load predictions:", error);

      setMessage({
        type: "error",
        text:
          error.response?.data?.detail ||
          "Unable to load match predictions."
      });
    }
  }, []);

  const loadPredictionData = useCallback(async () => {
    try {
      setLoading(true);
      setMessage(null);

      const [matchData, inningsData] = await Promise.all([
        predictionService.getMatches(),
        predictionService.getInnings()
      ]);

      setMatches(matchData);
      setInningsList(inningsData);

      const demoMatch = matchData.find(
        (match) => match.id === DEMO_MATCH_ID
      );

      const liveMatch = matchData.find(
        (match) => match.status?.toLowerCase() === "live"
      );

      const match = demoMatch || liveMatch || matchData[0] || null;

      setSelectedMatch(match);

      if (!match) {
        setSelectedInnings(null);
        setMyPredictions([]);
        setAllPredictions([]);
        return;
      }

      const matchInnings = inningsData
        .filter((innings) => innings.match_id === match.id)
        .sort(
          (a, b) => b.innings_number - a.innings_number
        );

      const activeInnings = matchInnings.find(
        (innings) =>
          innings.wickets < 10 &&
          innings.legal_balls < 120
      );

      setSelectedInnings(activeInnings || null);

      await loadMatchPredictions(match.id);

    } catch (error) {
      console.error("Failed to load prediction data:", error);

      setMessage({
        type: "error",
        text:
          error.response?.data?.detail ||
          "Unable to load prediction information."
      });
    } finally {
      setLoading(false);
    }
  }, [loadMatchPredictions]);

  useEffect(() => {
    loadPredictionData();
  }, [loadPredictionData]);

  const handleMatchChange = async (matchId) => {
    const match = matches.find(
      (item) => item.id === matchId
    );

    setSelectedMatch(match || null);
    setMessage(null);
    setMyPredictions([]);
    setAllPredictions([]);

    if (!match) {
      setSelectedInnings(null);
      return;
    }

    const matchInnings = inningsList
      .filter((innings) => innings.match_id === matchId)
      .sort(
        (a, b) => b.innings_number - a.innings_number
      );

    const activeInnings = matchInnings.find(
      (innings) =>
        innings.wickets < 10 &&
        innings.legal_balls < 120
    );

    setSelectedInnings(activeInnings || null);

    await loadMatchPredictions(matchId);
  };

  const handleSubmitPrediction = async (event) => {
    event.preventDefault();

    if (!selectedInnings || !selectedMatch) {
      setMessage({
        type: "error",
        text: "No active innings available for prediction."
      });

      return;
    }

    const currentOver = getCurrentOver(
      selectedInnings.legal_balls
    );

    const existingPrediction = myPredictions.find(
      (prediction) =>
        prediction.innings_id === selectedInnings.id &&
        prediction.over_number === currentOver
    );

    if (existingPrediction) {
      setMessage({
        type: "error",
        text: "You have already submitted a prediction for this over."
      });

      return;
    }

    try {
      setSubmitting(true);
      setMessage(null);

      const response = await predictionService.submitPrediction({
        innings_id: selectedInnings.id,
        predicted_runs: Number(predictedRuns),
        predicted_wickets: Number(predictedWickets)
      });

      setMyPredictions((previous) => [
        ...previous,
        response
      ]);

      await loadMatchPredictions(selectedMatch.id);

      setMessage({
        type: "success",
        text: "Your prediction was submitted successfully!"
      });

    } catch (error) {
      console.error("Prediction submission failed:", error);

      const status = error.response?.status;
      const detail = error.response?.data?.detail;

      if (status === 409) {
        await loadMatchPredictions(selectedMatch.id);

        setMessage({
          type: "error",
          text:
            detail ||
            "You have already submitted a prediction for this over."
        });
      } else {
        setMessage({
          type: "error",
          text:
            detail ||
            "Unable to submit your prediction."
        });
      }

    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <AppLoader
        message="Loading prediction centre..."
        fullScreen={false}
      />
    );
  }

  const legalBalls = selectedInnings?.legal_balls || 0;

  const completedOvers = Math.floor(legalBalls / 6);
  const remainingBalls = legalBalls % 6;

  const currentOver = selectedInnings
    ? getCurrentOver(legalBalls)
    : null;

  const progress = Math.min(
    (legalBalls / 120) * 100,
    100
  );

  const submittedPrediction = myPredictions.find(
    (prediction) =>
      prediction.innings_id === selectedInnings?.id &&
      prediction.over_number === currentOver
  );

  const inningsPredictions = allPredictions.filter(
    (prediction) =>
      prediction.innings_id === selectedInnings?.id
  );

  return (
    <div className="mx-auto max-w-7xl space-y-7">

      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-green-400">
            KRIKBUZZ LIVE
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            Match Predictions
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Predict match events and earn leaderboard points.
          </p>
        </div>

        <button
          onClick={loadPredictionData}
          className="flex items-center gap-2 rounded-lg border border-slate-700 bg-[#111827] px-4 py-2.5 text-sm text-white hover:border-green-500/50"
        >
          <RefreshCw size={15} />
          Refresh
        </button>
      </section>

      {selectedMatch && (
        <section className="rounded-2xl border border-slate-800 bg-[#111827] p-5 md:p-6">

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-green-400">
                Selected Match
              </p>

              <h2 className="mt-2 text-xl font-bold text-white">
                {selectedMatch.id === DEMO_MATCH_ID
                  ? "India vs Australia"
                  : "Match Centre"}
              </h2>

              <p className="mt-1 text-sm text-slate-400">
                {selectedMatch.venue || "Venue not available"}
              </p>
            </div>

            <span className="rounded-full border border-green-500/20 bg-green-500/10 px-3 py-1.5 text-xs font-semibold uppercase text-green-400">
              {selectedMatch.status}
            </span>
          </div>

          {matches.length > 1 && (
            <div className="mt-5">
              <label className="mb-2 block text-xs text-slate-400">
                Select match
              </label>

              <select
                value={selectedMatch.id}
                onChange={(event) =>
                  handleMatchChange(event.target.value)
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-3 text-sm text-white outline-none focus:border-green-500"
              >
                {matches.map((match) => (
                  <option key={match.id} value={match.id}>
                    {match.id === DEMO_MATCH_ID
                      ? "India vs Australia"
                      : `${match.match_type} - ${match.venue || "Match"}`}
                  </option>
                ))}
              </select>
            </div>
          )}
        </section>
      )}

      {!selectedMatch && (
        <div className="rounded-xl border border-slate-800 bg-[#111827] p-8 text-center">
          <Activity className="mx-auto text-slate-500" size={35} />

          <p className="mt-3 text-white">
            No matches available.
          </p>
        </div>
      )}

      {selectedMatch && selectedInnings && (
        <>
          <section className="grid gap-4 sm:grid-cols-3">

            <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">
              <div className="flex items-center gap-2 text-slate-400">
                <Activity size={17} />
                <span className="text-xs">Current Innings</span>
              </div>

              <h2 className="mt-3 text-2xl font-bold text-white">
                {selectedInnings.innings_number}
              </h2>
            </div>

            <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">
              <p className="text-xs text-slate-400">
                Overs Completed
              </p>

              <h2 className="mt-3 text-2xl font-bold text-green-400">
                {completedOvers}.{remainingBalls}
              </h2>
            </div>

            <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">
              <p className="text-xs text-slate-400">
                Current Score
              </p>

              <h2 className="mt-3 text-2xl font-bold text-white">
                {selectedInnings.total_runs}/{selectedInnings.wickets}
              </h2>
            </div>

          </section>

          <section className="rounded-xl border border-slate-800 bg-[#111827] p-5">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="font-semibold text-white">
                Innings Progress
              </h3>

              <span className="text-xs text-slate-400">
                {legalBalls}/120 legal balls
              </span>
            </div>

            <div className="h-2 overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full bg-green-400 transition-all"
                style={{ width: `${progress}%` }}
              />
            </div>
          </section>

          <section className="rounded-2xl border border-slate-800 bg-[#111827] p-5 md:p-7">

            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-green-500/10 text-green-400">
                <Target size={23} />
              </div>

              <div>
                <h2 className="text-lg font-bold text-white">
                  Predict Over {currentOver}
                </h2>

                <p className="text-xs text-slate-400">
                  Earn up to 20 points per prediction.
                </p>
              </div>
            </div>

            {submittedPrediction ? (
              <div className="rounded-xl border border-green-500/20 bg-green-500/5 p-6 text-center">

                <CheckCircle2
                  size={35}
                  className="mx-auto text-green-400"
                />

                <h3 className="mt-3 font-semibold text-white">
                  Prediction Submitted!
                </h3>

                <p className="mt-2 text-sm text-slate-400">
                  Runs: {submittedPrediction.predicted_runs}
                  {" · "}
                  Wickets: {submittedPrediction.predicted_wickets}
                </p>

                <p className="mt-2 text-xs text-slate-500">
                  Your prediction for over {currentOver} has been recorded.
                </p>

              </div>
            ) : (
              <form
                onSubmit={handleSubmitPrediction}
                className="space-y-6"
              >

                <div>
                  <div className="mb-3 flex items-center justify-between">
                    <label className="text-sm font-medium text-white">
                      Predicted Runs
                    </label>

                    <span className="text-xl font-bold text-green-400">
                      {predictedRuns}
                    </span>
                  </div>

                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={predictedRuns}
                    onChange={(event) =>
                      setPredictedRuns(Number(event.target.value))
                    }
                    className="w-full accent-green-400"
                  />

                  <div className="mt-2 flex justify-between text-xs text-slate-500">
                    <span>0 runs</span>
                    <span>100 runs</span>
                  </div>
                </div>

                <div>
                  <label className="mb-3 block text-sm font-medium text-white">
                    Predicted Wickets
                  </label>

                  <div className="grid grid-cols-6 gap-2 sm:grid-cols-11">
                    {Array.from({ length: 11 }, (_, index) => (
                      <button
                        key={index}
                        type="button"
                        onClick={() => setPredictedWickets(index)}
                        className={`rounded-lg border py-3 text-sm font-semibold transition ${
                          predictedWickets === index
                            ? "border-green-500 bg-green-500/10 text-green-400"
                            : "border-slate-700 bg-slate-900 text-slate-400 hover:border-slate-500"
                        }`}
                      >
                        {index}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex items-center gap-3 rounded-xl border border-yellow-500/20 bg-yellow-500/5 p-4">
                  <Trophy className="text-yellow-400" size={22} />

                  <div>
                    <p className="text-sm font-semibold text-white">
                      Maximum 20 points
                    </p>

                    <p className="text-xs text-slate-400">
                      10 points for runs + 10 points for wickets.
                    </p>
                  </div>
                </div>

                {message && (
                  <div
                    className={`flex items-start gap-2 rounded-lg border p-3 text-sm ${
                      message.type === "success"
                        ? "border-green-500/20 bg-green-500/5 text-green-400"
                        : "border-red-500/20 bg-red-500/5 text-red-400"
                    }`}
                  >
                    <AlertCircle size={17} className="mt-0.5 shrink-0" />
                    {message.text}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={submitting}
                  className="flex w-full items-center justify-center gap-2 rounded-xl bg-green-500 px-5 py-3.5 font-semibold text-slate-950 transition hover:bg-green-400 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {submitting ? (
                    <>
                      <LoaderCircle size={18} className="animate-spin" />
                      Submitting...
                    </>
                  ) : (
                    <>
                      <Target size={18} />
                      Submit Prediction
                    </>
                  )}
                </button>

              </form>
            )}

          </section>

          <section className="rounded-2xl border border-slate-800 bg-[#111827] p-5 md:p-6">

            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
                  <Users size={20} />
                </div>

                <div>
                  <h2 className="font-bold text-white">
                    Fans' Predictions
                  </h2>

                  <p className="text-xs text-slate-400">
                    All predictions in this innings
                  </p>
                </div>
              </div>

              <span className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-300">
                {inningsPredictions.length} predictions
              </span>
            </div>

            {inningsPredictions.length === 0 ? (
              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center">
                <Users className="mx-auto text-slate-500" size={30} />

                <p className="mt-3 text-sm text-slate-400">
                  No fans have submitted predictions for this innings yet.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[600px] text-left text-sm">

                  <thead>
                    <tr className="border-b border-slate-800 text-xs uppercase text-slate-500">
                      <th className="px-3 py-3">Fan</th>
                      <th className="px-3 py-3">Over</th>
                      <th className="px-3 py-3">Runs</th>
                      <th className="px-3 py-3">Wickets</th>
                      <th className="px-3 py-3">Points</th>
                      <th className="px-3 py-3">Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {inningsPredictions.map((prediction) => (
                      <tr
                        key={prediction.id}
                        className="border-b border-slate-800/70 last:border-0"
                      >
                        <td className="px-3 py-4 font-medium text-white">
                          {prediction.full_name}
                        </td>

                        <td className="px-3 py-4 text-slate-300">
                          {prediction.over_number}
                        </td>

                        <td className="px-3 py-4 text-slate-300">
                          {prediction.predicted_runs}
                        </td>

                        <td className="px-3 py-4 text-slate-300">
                          {prediction.predicted_wickets}
                        </td>

                        <td className="px-3 py-4 font-semibold text-green-400">
                          {prediction.points}
                        </td>

                        <td className="px-3 py-4">
                          {prediction.actual_runs !== null &&
                          prediction.actual_wickets !== null ? (
                            <span className="rounded-full bg-green-500/10 px-2.5 py-1 text-xs font-medium text-green-400">
                              Settled
                            </span>
                          ) : (
                            <span className="rounded-full bg-yellow-500/10 px-2.5 py-1 text-xs font-medium text-yellow-400">
                              Pending
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>

                </table>
              </div>
            )}

          </section>
        </>
      )}

      {selectedMatch && !selectedInnings && (
        <div className="rounded-xl border border-yellow-500/20 bg-[#111827] p-7 text-center">

          <Activity
            size={32}
            className="mx-auto text-yellow-400"
          />

          <h2 className="mt-3 font-semibold text-white">
            No active innings available
          </h2>

          <p className="mt-2 text-sm text-slate-400">
            Predictions are unavailable because the selected match has no unfinished innings.
          </p>

        </div>
      )}

    </div>
  );
}

export default PredictionsPage;
