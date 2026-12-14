import argparse
import csv
import os
from datetime import datetime

from sqlalchemy import and_, or_, select
from tqdm import tqdm

from constants import VENUES
from database import Session
from models import Race, Ticket


def main():
    now = datetime.now()
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--start-date", type=int, default=int(now.strftime("%Y0101")))
    parser.add_argument("-e", "--end-date", type=int, default=int(now.strftime("%Y1231")))

    args = parser.parse_args()

    try:
        datetime.strptime(str(args.start_date), "%Y%m%d")
        datetime.strptime(str(args.end_date), "%Y%m%d")
    except ValueError:
        return

    race_list = Session.scalars(
        select(Race)
        .where(
            Race.is_cancel == 0,
            Race.date >= args.start_date,
            Race.date <= args.end_date,
            Race.grade.is_not(None),
            Race.venue.is_not(None),
            Race.day_number.is_not(None),
            Race.is_last_day.is_not(None),
            Race.race_number.is_not(None),
            Race.has_stabilizer.is_not(None),
            Race.before_info_temperature.is_not(None),
            Race.before_info_weather.is_not(None),
            Race.before_info_wind_speed.is_not(None),
            Race.before_info_wind_direction.is_not(None),
            Race.before_info_water_temperature.is_not(None),
            Race.before_info_wave_height.is_not(None),
        )
        .order_by(Race.date.asc(), Race.deadline.asc())
    ).all()

    before_deadline_bet_race = 0
    before_deadline_hit_race = 0
    before_deadline_bet_money = 0
    before_deadline_hit_money = 0
    before_deadline_peak = 0
    before_deadline_max_dd = 0

    deadline_bet_race = 0
    deadline_hit_race = 0
    deadline_bet_money = 0
    deadline_hit_money = 0
    deadline_peak = 0
    deadline_max_dd = 0

    with open(
        os.path.join(os.getcwd(), "temp", "before_deadline_vs_deadline.tsv"),
        "w",
        newline="",
        encoding="utf-8",
    ) as f:
        writer = csv.writer(f, delimiter="\t")

        progress_bar = tqdm(race_list)
        for index, race in enumerate(progress_bar):
            if index % 100 == 0:
                progress_bar.set_description(f"{race.id}")
            ticket_list = Session.scalars(
                select(Ticket).where(
                    Ticket.race_id == race.id,
                    Ticket.first != 1,
                    Ticket.before_deadline_odds.is_not(None),
                    Ticket.before_deadline_odds_expected_value.is_not(None),
                    Ticket.deadline_odds.is_not(None),
                    Ticket.deadline_odds_expected_value.is_not(None),
                    or_(
                        and_(
                            Ticket.before_deadline_odds >= 100.0,
                            Ticket.before_deadline_odds < 300.0,
                            Ticket.before_deadline_odds_expected_value >= 1.50,
                        ),
                        and_(
                            Ticket.deadline_odds >= 100.0,
                            Ticket.deadline_odds < 300.0,
                            Ticket.deadline_odds_expected_value >= 1.50,
                        ),
                    ),
                )
            ).all()
            for ticket in ticket_list:
                row = []
                row.append(race.id)
                row.append(datetime.strptime(str(race.date), "%Y%m%d").strftime("%Y/%m/%d"))
                row.append(race.grade)
                row.append(VENUES[race.venue])
                row.append(ticket.first)
                row.append(ticket.second)
                row.append(ticket.third)
                row.append(ticket.before_deadline_odds)
                row.append(ticket.before_deadline_odds_expected_value)
                row.append(ticket.deadline_odds)
                row.append(ticket.deadline_odds_expected_value)
                row.append(ticket.deadline_odds - ticket.before_deadline_odds)
                row.append(ticket.deadline_odds_expected_value - ticket.before_deadline_odds_expected_value)
                row.append("★" if ticket.is_win == 1 else "")
                writer.writerow(row)

            before_deadline_ticket_list = [
                ticket
                for ticket in ticket_list
                if 100.0 <= ticket.before_deadline_odds < 300.0 and ticket.before_deadline_odds_expected_value >= 1.50
            ]
            if before_deadline_ticket_list:
                before_deadline_bet_race += 1
                for before_deadline_ticket in before_deadline_ticket_list:
                    before_deadline_bet_money += 100
                    if before_deadline_ticket.is_win == 1:
                        before_deadline_hit_race += 1
                        before_deadline_hit_money += round(100 * race.odds_trifecta)
                if before_deadline_hit_money - before_deadline_bet_money > before_deadline_peak:
                    before_deadline_peak = before_deadline_hit_money - before_deadline_bet_money
                if (
                    before_deadline_hit_money - before_deadline_bet_money - before_deadline_peak
                    < before_deadline_max_dd
                ):
                    before_deadline_max_dd = (
                        before_deadline_hit_money - before_deadline_bet_money - before_deadline_peak
                    )

            deadline_ticket_list = [
                ticket
                for ticket in ticket_list
                if 100.0 <= ticket.deadline_odds < 300.0 and ticket.deadline_odds_expected_value >= 1.50
            ]
            if deadline_ticket_list:
                deadline_bet_race += 1
                for deadline_ticket in deadline_ticket_list:
                    deadline_bet_money += 100
                    if deadline_ticket.is_win == 1:
                        deadline_hit_race += 1
                        deadline_hit_money += round(100 * race.odds_trifecta)
                if deadline_hit_money - deadline_bet_money > deadline_peak:
                    deadline_peak = deadline_hit_money - deadline_bet_money
                if deadline_hit_money - deadline_bet_money - deadline_peak < deadline_max_dd:
                    deadline_max_dd = deadline_hit_money - deadline_bet_money - deadline_peak

    before_deadline_hit_rate = (
        round((before_deadline_hit_race / before_deadline_bet_race) * 100, 1) if before_deadline_bet_race > 0 else 0.0
    )
    before_deadline_roi = (
        round((before_deadline_hit_money / before_deadline_bet_money) * 100, 1)
        if before_deadline_bet_money > 0
        else 0.0
    )

    deadline_hit_rate = round((deadline_hit_race / deadline_bet_race) * 100, 1) if deadline_bet_race > 0 else 0.0
    deadline_roi = round((deadline_hit_money / deadline_bet_money) * 100, 1) if deadline_bet_money > 0 else 0.0

    print()
    print(f"{'':<10}{'Before D.':>12}{'Deadline':>12}")
    print("-" * 34)
    print(f"{'bet race':<10}{before_deadline_bet_race:>12,}{deadline_bet_race:>12,}")
    print(f"{'hit race':<10}{before_deadline_hit_race:>12,}{deadline_hit_race:>12,}")
    print(f"{'hit rate':<10}{before_deadline_hit_rate:>11.1f}%{deadline_hit_rate:>11.1f}%")
    print(f"{'bet money':<10}{before_deadline_bet_money:>12,}{deadline_bet_money:>12,}")
    print(f"{'hit money':<10}{before_deadline_hit_money:>12,}{deadline_hit_money:>12,}")
    print(
        f"{'result':<10}{before_deadline_hit_money - before_deadline_bet_money:>+12,}{deadline_hit_money - deadline_bet_money:>+12,}"
    )
    print(f"{'roi':<10}{before_deadline_roi:>11.1f}%{deadline_roi:>11.1f}%")
    print(f"{'max dd':<10}{-before_deadline_max_dd:>12,}{-deadline_max_dd:>12,}")


if __name__ == "__main__":
    main()
