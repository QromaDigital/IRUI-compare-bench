//! The shared program in egui (eframe, glow renderer), default reactive mode:
//! eframe repaints only on input or when egui asks for it.
use eframe::egui;

fn main() -> eframe::Result {
    let opts = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_title("idle-bench")
            .with_inner_size([900.0, 700.0]),
        ..Default::default()
    };
    let mut opened: Option<usize> = None;
    eframe::run_ui_native("idle-bench", opts, move |ui, _frame| {
        egui::CentralPanel::default().show(ui, |ui| {
            ui.label(match opened {
                Some(i) => format!("opened row {i}"),
                None => "idle benchmark".to_owned(),
            });
            egui::ScrollArea::vertical().show(ui, |ui| {
                for i in 0..60 {
                    ui.horizontal(|ui| {
                        ui.label(format!("row {i}"));
                        if ui.button("open").clicked() {
                            opened = Some(i);
                        }
                        ui.label("ready");
                    });
                }
            });
        });
    })
}
