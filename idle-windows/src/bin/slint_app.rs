//! The shared program in Slint. SLINT_BACKEND picks the renderer; `tick` as the
//! first argument changes the title label ten times a second.
slint::include_modules!();

fn main() {
    let ui = Bench::new().expect("window");
    let timer = slint::Timer::default();
    if std::env::args().nth(1).as_deref() == Some("tick") {
        let weak = ui.as_weak();
        timer.start(
            slint::TimerMode::Repeated,
            std::time::Duration::from_millis(100),
            move || {
                if let Some(ui) = weak.upgrade() {
                    ui.set_tick(ui.get_tick() + 1);
                }
            },
        );
    }
    ui.run().expect("event loop");
}
