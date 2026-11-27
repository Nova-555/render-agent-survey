class DigestJob
  include Sidekiq::Job
  def perform(user_id)
    Rails.logger.info("sending digest to #{user_id}")
  end
end
