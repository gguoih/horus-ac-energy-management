from acsim.simulation import run_all

if __name__ == "__main__":
    scenarios = [
        {"controller_type": "legacy", "use_economizer": False, "label": "Legacy"},
        {"controller_type": "pid", "use_economizer": False, "label": "PID"},
        {"controller_type": "mpc", "use_economizer": False, "label": "MPC"},
        {"controller_type": "legacy", "use_economizer": True, "label": "Legacy+Eco"},
        {"controller_type": "pid", "use_economizer": True, "label": "PID+Eco"},
    ]

    all_summaries = []
    for sc in scenarios:
        print(f"\n=== Scenario: {sc['label']} ===")
        summaries = run_all(
            use_epw=True,
            epw_start_index=4704,
            controller_type=sc["controller_type"],
            use_economizer=sc["use_economizer"],
        )
        for item in summaries:
            all_summaries.append(item)
            print(
                f"{item['ac_kind']:12s} | {item['strategy']:9s} | "
                f"{item['energy_kwh']:7.3f} kWh | "
                f"eco: {item['eco_energy_kwh']:6.3f} kWh | "
                f"comfort: {item['occupied_overtemp_degree_hours']:.3f} °C·h"
            )

    print("\nOutputs saved in ./results/")
